# Changelog v7.0.0 — Cycle de vente & facturation électronique

**Date de release :** 2026-06-12  
**Scope :** 18 tickets (TICKET-156 → TICKET-173) · Epic 7

**Contexte réglementaire :** réforme française de la facturation électronique — réception obligatoire
pour toutes les entreprises en septembre 2026, émission PME en septembre 2027. Cette release apporte
le support **Factur-X** (PDF/A-3 + XML CII EN 16931).

---

## Catalogue articles (P1)

### TICKET-158 — Modèle DB + API CRUD
- Modèle `Article` (code unique, type PRODUIT/SERVICE, prix HT, taux TVA, compte de produit classe 7)
- Migration `0013_articles`, permissions `articles.read/write/delete` + matrice rôles
- API `/api/articles` : CRUD, recherche, désactivation logique si l'article est référencé
- Seed démo : 5 articles

### TICKET-166 — UI catalogue + picker
- Page `/articles` : CRUD complet avec filtres et badges
- Picker article dans le formulaire facture : préremplit désignation, prix et TVA

---

## Devis (P1)

### TICKET-159 — Modèle + API + workflow
- Modèles `Devis`/`LigneDevis`, migration `0014_devis`, numérotation `DEV-YYYYMMDD-NNNNN`
- Machine à états : BROUILLON → ENVOYE → ACCEPTE/REFUSE → CONVERTI
- Statut **EXPIRE dérivé** à la lecture (aucun job batch) ; totaux recalculés côté serveur
- Permissions `devis.read/write/delete`

### TICKET-160 — PDF + conversion
- `generate_devis_pdf` (mention validité + bon pour accord)
- `POST /api/devis/{id}/convertir` : conversion **atomique** d'un devis ACCEPTE en facture BROUILLON
  (lignes copiées, `reference_externe` = numéro du devis, double conversion → 409)

### TICKET-167 — UI devis
- Page `/devis` : liste filtrée par badges de statut, formulaire avec picker articles,
  transitions, téléchargement PDF, conversion avec lien vers la facture créée

---

## Factures récurrentes (P2)

### TICKET-161 — Modèle + API
- Modèles `FactureRecurrente`/`LigneFactureRecurrente`, migration `0015_factures_recurrentes`
- 4 périodicités (mensuelle → annuelle), `jour_emission` borné 1–28, échéance paramétrable
- Lien `factures.facture_recurrente_id` pour la traçabilité des factures générées

### TICKET-162 — Scheduler
- `recurrence_service.py` : job APScheduler quotidien (06:00 UTC)
- **Advisory lock PostgreSQL** (`pg_try_advisory_lock`) : un seul worker gunicorn exécute le job
- Idempotence par avancement de `prochaine_emission` ; rattrapage sans rafale ;
  désactivation automatique à `date_fin` ; itération multi-tenant

### TICKET-168 — UI factures récurrentes
- Page `/factures-recurrentes` : CRUD, pause/reprise, « Générer maintenant », historique des factures

---

## Pièces jointes (P1)

### TICKET-163 — GED polymorphe
- Modèle `PieceJointe` (FACTURE, ECRITURE_GL, DEVIS, AVOIR), migration `0016_pieces_jointes`
- Stockage disque sous UUID (anti path-traversal), extensions whitelistées, **magic bytes** vérifiés,
  taille max 10 Mo, permission héritée du parent
- Atomicité fichier+DB dans les deux sens ; volume `tenants_files_data` documenté au backup

### TICKET-169 — Composant UI partagé
- `PiecesJointesComponent` (drag & drop, progression, téléchargement) + modale générique
- Intégré sur factures, devis et avoirs

---

## Factur-X (P1)

### TICKET-164 — PDF/A-3 + XML EN 16931
- `facturx_service.py` : XML CII profil EN 16931 validé XSD (lib `factur-x` Akretion),
  ventilation TVA par taux en `Decimal`, embarquement PDF/A-3
- Migration `0017_facturx_champs_legaux` : `tiers.tva_intracom` + `tiers.code_pays`
- `GET /api/factures/{id}/facturx` (VENTE émise/payée uniquement)
- `GET /api/factures/{id}/facturx/verifier` : pré-contrôle listant les champs légaux manquants en français
- Fichier exemple : `Docs/exemples/facture-facturx-exemple.pdf`

### TICKET-170 — UI Factur-X + menu
- Bouton « Factur-X » sur les factures émises : vérification puis téléchargement,
  ou modale listant les informations manquantes avec liens vers tiers/paramètres
- Formulaire tiers enrichi (TVA intracommunautaire, pays)
- Menu Facturation : Devis, Factures récurrentes, Articles (permissions associées)

---

## Qualité (TICKET-165, 171, 172)

- **TICKET-165** : interfaces TS + 27 méthodes API Angular (articles, devis, récurrentes, PJ, Factur-X)
- **TICKET-171** : 59 nouveaux tests pytest (5 fichiers) — workflow devis complet, conversion atomique,
  idempotence scheduler, sécurité upload (path traversal, MIME spoofé), round-trip Factur-X.
  Réparation de 8 tests préexistants cassés (import `_next_lettre`, seed Epic 5, permission relances,
  scrubbing email)
- **TICKET-172** : 3 specs Playwright (12 scénarios) — devis bout en bout, articles/récurrentes, PJ/Factur-X

---

## Statistiques

| Indicateur | Valeur |
|---|---|
| Tickets Epic 7 | 18/18 |
| Migrations | 0013 → 0017 (5) |
| Nouvelles tables | 7 |
| Nouvelles routes API | 30+ |
| Nouvelles pages Angular | 3 (+1 composant partagé) |
| Tests pytest | 363 au total (suite verte) |
| Tests Vitest | 22 (suite verte) |
| Specs Playwright | 11 fichiers / 45 tests |
| Dépendances ajoutées | `apscheduler`, `factur-x` |
