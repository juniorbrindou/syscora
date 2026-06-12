# Architecture — Epic 7 : Cycle de vente & facturation électronique

**Version cible :** `v7.0.0` · **Rédigé le :** 2026-06-12 (TICKET-156)  
Index → [README.md](./README.md) · Suivi → [../STATUS.md](../STATUS.md)

---

## 1. Contexte & motivation

L'analyse comparative post-v6.0.0 avec le projet de référence (`D:\NetAppli\framework\app\Modules\Accounting`)
identifie la facturation comme le domaine au plus gros écart fonctionnel : pas de devis, pas de catalogue
articles, pas de factures récurrentes, pas de pièces jointes, pas de facturation électronique.

**Contrainte réglementaire** : réforme française de la facturation électronique — réception obligatoire pour
toutes les entreprises en **septembre 2026**, émission PME en **septembre 2027**. Le format pivot est
**Factur-X** : PDF/A-3 avec XML CII conforme **EN 16931**.

## 2. Vue d'ensemble du cycle de vente cible

```
Catalogue articles ──┐
                     ▼
   DEVIS (BROUILLON → ENVOYE → ACCEPTE) ──convertir──▶ FACTURE (BROUILLON) ──émettre──▶ EMISE ──▶ PAYEE
                     │                                       ▲                            │
                     │                                       │                            ├──▶ PDF classique
   FACTURE RÉCURRENTE (scheduler quotidien) ─────────────────┘                            └──▶ Factur-X (PDF/A-3)
                     
   PIÈCES JOINTES : attachables à FACTURE / ECRITURE_GL / DEVIS / AVOIR
```

Principe directeur : **le flux facture existant n'est pas modifié**. Devis convertis et factures générées
par récurrence produisent des factures `BROUILLON` ordinaires qui suivent ensuite le circuit
émission → écriture GL → PDF déjà en place.

## 3. Modèle de données

### 3.1 Nouvelles tables

| Table | Migration | Rôle |
|---|---|---|
| `articles` | `0013_articles` | Catalogue produits/services |
| `devis` + `lignes_devis` | `0014_devis` | Propositions commerciales |
| `factures_recurrentes` + `lignes_facture_recurrente` | `0015_factures_recurrentes` | Modèles d'abonnement |
| `pieces_jointes` | `0016_pieces_jointes` | GED polymorphe |

### 3.2 Colonnes ajoutées

| Table | Colonne | Migration | Rôle |
|---|---|---|---|
| `factures` | `facture_recurrente_id` FK nullable | `0015` | Traçabilité génération |
| `tiers` | `tva_intracom` String(20) nullable | `0017_facturx_champs_legaux` | Champ légal EN 16931 |
| `tiers` | `code_pays` String(2) default `FR` | `0017` | Champ légal EN 16931 |

### 3.3 Enums

- `TypeArticle` : `PRODUIT` / `SERVICE`
- `DevisStatut` : `BROUILLON` / `ENVOYE` / `ACCEPTE` / `REFUSE` / `EXPIRE` / `CONVERTI`
- `PeriodiciteRecurrence` : `MENSUELLE` / `TRIMESTRIELLE` / `SEMESTRIELLE` / `ANNUELLE`
- `EntitePieceJointe` : `FACTURE` / `ECRITURE_GL` / `DEVIS` / `AVOIR`

### 3.4 Machine à états devis

```
BROUILLON ──envoyer──▶ ENVOYE ──accepter──▶ ACCEPTE ──convertir──▶ CONVERTI
    │                    │
    │                    ├──refuser──▶ REFUSE
    │                    └──(date_validite < now, dérivé à la lecture)──▶ EXPIRE
    └── seul état modifiable / supprimable
```

`EXPIRE` est un **état dérivé** : aucun job batch ne mute le statut ; l'API retourne `EXPIRE` pour un devis
`ENVOYE` dont `date_validite` est dépassée. Avantage : pas de course scheduler/utilisateur, pas de migration
de données. Un devis expiré reste refusable/acceptable ? **Non** — les transitions vérifient la date.

## 4. Décisions structurantes

### D1 — Numérotation devis
Format `DEV-YYYYMMDD-NNNNN`, même mécanisme séquentiel que les références `ECR-`. La conversion pose
`facture.reference_externe = devis.numero` pour la traçabilité croisée.

### D2 — Conversion atomique
Création facture + lignes + statut `CONVERTI` + `devis.facture_id` en **une seule transaction** (pattern
atomicité TICKET-145). Conversion permise uniquement depuis `ACCEPTE` (409 si déjà `CONVERTI`).

### D3 — Scheduler & multi-workers
Le backend tourne sous **gunicorn 4 workers** (TICKET-151) : chaque worker embarque un `BackgroundScheduler`
APScheduler, mais le job quotidien (06:00 UTC) s'exécute sous **`pg_try_advisory_lock`** — un seul worker
obtient le verrou, les autres sortent immédiatement. Idempotence garantie par l'avancement de
`prochaine_emission` dans la même transaction que la création de facture.

Rattrapage : un modèle en retard de N périodes génère **une seule** facture puis recale `prochaine_emission`
sur la prochaine échéance future (pas de rafale après une interruption de service).

### D4 — Stockage pièces jointes
- Disque local `backend/uploads/pieces_jointes/` (volume Docker `uploads_data`, inclus au backup).
- Nom de stockage = `uuid4().hex` + extension validée → aucun nom client sur le disque (anti path traversal).
- Extensions : `pdf png jpg jpeg xlsx xls csv txt` · taille max **10 Mo** · vérification des magic bytes.
- Permission = celle du parent (`FACTURES_READ` pour lire une PJ de facture, etc.).
- Atomicité : upload = écrire fichier → commit DB → (échec ⇒ unlink) ; suppression = commit DB → unlink.

### D5 — Librairie Factur-X
**`factur-x`** (Akretion) : génère le PDF/A-3 et valide le XML contre les XSD officiels. Profil retenu :
**EN 16931** (le profil BASIC est insuffisant pour la réforme, EXTENDED inutile ici). Le XML CII est
construit par `facturx_service.py` à partir de `ParametresSociete` (vendeur — SIRET/TVA déjà en base),
`Tiers` (acheteur — champs ajoutés en `0017`), lignes et ventilation TVA par taux (`Decimal` strict).
Endpoint `/verifier` de pré-contrôle : liste les champs légaux manquants en français sans générer.

### D6 — Permissions
Nouvelles : `articles.read/write/delete`, `devis.read/write/delete`.
Récurrentes et pièces jointes réutilisent les permissions du parent (`factures.*`).

| Rôle | articles | devis |
|---|---|---|
| admin | read/write/delete | read/write/delete |
| comptable | read/write | read/write |
| manager | read | read |

### D7 — Frontend
Patterns Epic 6 obligatoires : composants standalone extraits dès le départ (leçon TICKET-150),
`takeUntilDestroyed(destroyRef)`, `forkJoin` au `ngOnInit`, erreurs via `getApiErrorMessage` (jamais de
code brut). Composant partagé `PiecesJointesComponent` (modèle : `ExportButtonComponent` Epic 5).

## 5. Surface API

| Préfixe | Routes | Tickets |
|---|---|---|
| `/api/articles` | CRUD + recherche | 158 |
| `/api/devis` | CRUD + `envoyer/accepter/refuser` + `pdf` + `convertir` | 159–160 |
| `/api/factures-recurrentes` | CRUD + `toggle` + `generer` | 161–162 |
| `/api/pieces-jointes` | upload/liste/download/delete par `{entite_type}/{entite_id}` | 163 |
| `/api/factures/{id}/facturx` + `/facturx/verifier` | génération + pré-contrôle | 164 |

Toutes les réponses : `ApiResponse[T]` / `PaginatedResponse[T]` ; erreurs `HTTPException` avec messages
français centralisés dans `messages.py`.

## 6. Risques & mitigations

| Risque | Mitigation |
|---|---|
| Double génération récurrente (4 workers) | Advisory lock + idempotence par `prochaine_emission` |
| XML Factur-X non conforme | Validation XSD embarquée + test round-trip + endpoint `/verifier` |
| Upload malveillant | UUID disque, whitelist extensions, magic bytes, taille bornée, Content-Disposition attachment |
| Divergence totaux devis/facture | Totaux recalculés serveur dans les deux entités, copie ligne à ligne à la conversion |
| Mois courts (récurrence) | `jour_emission` borné 1–28 |
