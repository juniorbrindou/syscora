# TICKET-003 — Blocage saisie sur période clôturée

| Champ | Valeur |
|---|---|
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Périodes comptables / Grand Livre |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

La clôture de période (`PATCH /api/periodes/{id}/cloturer`) verrouille correctement les écritures GL existantes (`is_locked = True`) et empêche leur suppression. En revanche, **aucun contrôle n'empêche la création** de nouvelles écritures dont la `date_ecriture` tombe dans une période déjà clôturée.

## Problème actuel

| Route | Vérifie période clôturée ? |
|---|---|
| `POST /grand-livre` | ❌ Non |
| `PATCH /factures/{id}/emettre` (génère GL) | ❌ Non |
| `POST /paiements` (génère GL) | ❌ Non |
| `DELETE /grand-livre/{id}` | ✅ Oui (`is_locked`) |

Conséquence : une période clôturée peut être « contaminée » par de nouvelles écritures non verrouillées, invalidant l'intégrité comptable.

## Objectif

Centraliser une fonction de validation et **refuser toute écriture** (directe ou indirecte) dont la date appartient à une `PeriodeComptable` avec `is_closed = True`.

## Périmètre

### In scope

1. **Service** `backend/periode_service.py` :
   - `assert_date_ecriture_autorisee(db: Session, date_ecriture: datetime) -> None`
   - Lève `HTTPException(400, detail="La période comptable « … » est clôturée pour cette date")` si bloqué.
   - Logique de chevauchement alignée sur `router_periodes.cloturer_periode` :
     - `debut = datetime(exercice, mois_debut, 1)`
     - `fin` = dernier instant du mois `mois_fin` (ou 1er jour mois suivant en exclusif, comme clôture actuelle).

2. **Appels obligatoires** avant commit :
   - `router_grand_livre.create_ecriture_gl`
   - `router_facturation._generer_ecritures_comptables` (via `emettre_facture`)
   - `router_paiements` — fonction générant l'écriture GL paiement

3. Tests pytest :
   - Créer période jan–mars 2026, clôturer, tenter écriture GL au 15/02/2026 → 400.
   - Écriture au 15/04/2026 → 201 (période ouverte ou hors période).

### Out of scope

- Réouverture de période → TICKET-010.
- Modification d'écriture existante (pas de PATCH update GL aujourd'hui).
- Verrouillage rétroactif automatique à la clôture des écritures créées après coup (corrigé par blocage préventif).

## Critères d'acceptation

- [x] Impossible de créer une écriture GL dans une période clôturée (message d'erreur explicite avec libellé période).
- [x] Impossible d'émettre une facture dont `date_facture` tombe en période clôturée.
- [x] Impossible d'enregistrer un paiement générant une écriture en période clôturée.
- [x] Dates en timezone UTC cohérentes avec le code existant de clôture.
- [x] Cas limite : date sans période définie → **autoriser** (comportement actuel préservé) OU documenter décision produit.
- [x] Tests automatisés pour les 3 flux.

## Tâches techniques

### 1. Requête période clôturée

```python
def find_closed_periode_for_date(db: Session, dt: datetime) -> PeriodeComptable | None:
    # Extraire année/mois de dt (UTC)
    # Chercher PeriodeComptable où exercice, mois_debut <= mois <= mois_fin, is_closed=True
```

Attention : une période peut couvrir plusieurs mois ; la clôture verrouille toute la plage.

### 2. Factoriser calcul bornes dates

Extraire `_periode_bounds(periode: PeriodeComptable) -> tuple[datetime, datetime]` partagé entre clôture et validation (éviter divergence de logique).

### 3. Intégration

- Import `assert_date_ecriture_autorisee` dans les 3 routers.
- Appeler **avant** `db.add(ecriture)`.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/periode_service.py` | **Nouveau** |
| `backend/router_periodes.py` | Refactor bounds partagés |
| `backend/router_grand_livre.py` | Validation date |
| `backend/router_facturation.py` | Validation date émission |
| `backend/router_paiements.py` | Validation date paiement |
| `backend/tests/test_periodes_blocage.py` | **Nouveau** |

## Dépendances

- Aucune.
- TICKET-008 et TICKET-010 en bénéficient.

## Risques et notes

- **Chevauchement de périodes** : déjà interdit à la création ; si données legacy incohérentes, prioriser la période la plus restrictive (closed wins).
- **Factures brouillon** : seule l'émission doit être bloquée, pas la création brouillon.

## Definition of Done

- Tests CI verts.
- Vérification manuelle : clôturer Q1, tenter saisie GL février → refus.
