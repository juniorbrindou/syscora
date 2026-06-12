# Epic 7 — Cycle de vente & facturation électronique

**Version :** `v7.0.0` · **Statut :** ✅ Livré (18/18 tickets) — tag `v7.0.0` · 2026-06-12  
Plan → [STATUS.md](../STATUS.md) · Phases → [PHASES.md](../PHASES.md) · Architecture → [ARCHITECTURE-CYCLE-VENTE-EINVOICING.md](./ARCHITECTURE-CYCLE-VENTE-EINVOICING.md)

## Contexte

Analyse comparative post-v6.0.0 (2026-06-12) avec le projet de référence (`D:\NetAppli\framework\app\Modules\Accounting`) :
la facturation est le domaine avec le plus gros écart fonctionnel — pas de devis, pas de catalogue articles,
pas de factures récurrentes, pas de pièces jointes, pas de facturation électronique.

**Urgence réglementaire** : la réforme française impose la réception de factures électroniques à toutes les
entreprises dès **septembre 2026** (émission PME : septembre 2027). Le support **Factur-X** (PDF/A-3 + XML EN 16931)
est une exigence de marché immédiate.

## Périmètre

| Bloc | Description |
|---|---|
| **Catalogue articles** | Produits/services avec prix, TVA et compte de produit par défaut, picker à la saisie |
| **Devis** | CRUD + machine à états (BROUILLON → ENVOYE → ACCEPTE/REFUSE/EXPIRE → CONVERTI), PDF, conversion en facture |
| **Factures récurrentes** | Modèles + 4 périodicités, scheduler APScheduler avec advisory lock PostgreSQL (gunicorn multi-workers) |
| **Pièces jointes** | GED légère polymorphe (factures, écritures GL, devis, avoirs), upload sécurisé, composant UI partagé |
| **Factur-X** | PDF/A-3 + XML CII profil EN 16931, pré-contrôle de conformité, champs légaux tiers |

## Migrations

Chaîne Alembic : `0012_exercice_avoir_relance` → `0013_articles` → `0014_devis` → `0015_factures_recurrentes` → `0016_pieces_jointes` → `0017_facturx_champs_legaux`

## Nouvelles permissions

`articles.read/write/delete` · `devis.read/write/delete` (récurrentes et pièces jointes réutilisent les permissions du parent)

## Index tickets

| # | Titre | Phase | Priorité | Effort | Statut |
|---|---|---|---|---|---|
| 156 | Architecture doc + PRD Epic 7 | Architecture | P2 | M | ✅ livré |
| 157 | Roadmap & priorités Epic 7 | Architecture | P2 | S | ✅ livré |
| 158 | Catalogue articles — modèle DB + API CRUD | Backend articles | **P1** | M | ✅ livré |
| 159 | Devis — modèle DB + API CRUD + workflow statuts | Backend devis | **P1** | L | ✅ livré |
| 160 | Devis — PDF + conversion devis → facture | Backend devis | **P1** | M | ✅ livré |
| 161 | Factures récurrentes — modèle DB + API CRUD | Backend récurrentes | P2 | M | ✅ livré |
| 162 | Scheduler — génération automatique récurrentes | Backend récurrentes | P2 | M | ✅ livré |
| 163 | Pièces jointes — modèle, stockage + API sécurisée | Backend PJ | **P1** | M | ✅ livré |
| 164 | Factur-X — PDF/A-3 + XML EN 16931 | Backend e-invoicing | **P1** | L | ✅ livré |
| 165 | api.service Angular + interfaces TS Epic 7 | Frontend | P2 | S | ✅ livré |
| 166 | UI catalogue articles + picker facture | Frontend | P2 | M | ✅ livré |
| 167 | UI devis — liste, formulaire, workflow, conversion | Frontend | **P1** | L | ✅ livré |
| 168 | UI factures récurrentes | Frontend | P2 | M | ✅ livré |
| 169 | UI pièces jointes — composant partagé | Frontend | P2 | M | ✅ livré |
| 170 | UI Factur-X + champs légaux tiers + menu | Frontend | P2 | S | ✅ livré |
| 171 | Tests pytest Epic 7 (5 fichiers, ≥ 30 tests) | Qualité | P2 | M | ✅ livré |
| 172 | Tests E2E Playwright Epic 7 (3 specs) | Qualité | P2 | M | ✅ livré |
| 173 | Tag v7.0.0 & documentation finale | Release | P3 | S | ✅ livré |

**Total : 18 tickets (156–173)**

## Ordre d'exécution

```
156 → 157 → 158 → 159 → 160 → 161 → 162 → 163 → 164   (backend)
    → 165 → 166 → 167 → 168 → 169 → 170                (frontend)
    → 171 → 172 → 173                                  (qualité & release)
```
