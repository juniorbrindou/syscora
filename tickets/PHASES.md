# Roadmap tickets — Epic 1 (livré) & Epic 2 (actif)

**Epic 1 — MVP v1.0.0** : terminé, archivé dans [Epic 1/](./Epic%201/) (tickets 001–041, tag `v1.0.0`).  
**Epic 2 — Complétion produit post-MVP** : backlog actif → [STATUS.md](./STATUS.md)

## Epic 1 — MVP v1.0.0 (livré)

| Phase | Objectif | Tickets | Statut |
|---|---|---|---|
| **Backend comptabilité** | PDF, audit, périodes, budgets, trésorerie, GL | [001](./Epic 1/TICKET-001-export-pdf-factures.md) → [010](./Epic 1/TICKET-010-reouverture-periode-comptable.md) | ✅ Epic 1 |
| **1 — Core & auth** | BDD alignée, emails, parcours auth complet | [011](./Epic 1/TICKET-011-migration-email-verified.md) → [013](./Epic 1/TICKET-013-auth-frontend-e2e.md) | ✅ Epic 1 |
| **3 — Frontend** | Brancher l'UI sur les APIs backend livrées | [014](./Epic 1/TICKET-014-ui-pdf-factures.md) → [024](./Epic 1/TICKET-024-ux-permissions-dark-responsive.md), [037](./Epic 1/TICKET-037-ui-sidebar-retractable.md) → [041](./Epic 1/TICKET-041-ui-sidebar-contraste-texte.md) | ✅ Epic 1 |
| **4 — Qualité & ops** | Tests stables, CI, observabilité | [025](./Epic 1/TICKET-025-pytest-conftest-stable.md) → [027](./Epic 1/TICKET-027-logs-structure.md), [026](./Epic 1/TICKET-026-ci-github-actions.md) | ✅ Epic 1 |
| **Backend polish** | Paramètres société (API), budget analytique | [028](./Epic 1/TICKET-028-parametres-societe.md), [029](./Epic 1/TICKET-029-budget-analytique-complet.md) | ✅ Epic 1 (UI paramètres → Epic 2) |
| **Documentation** | Roadmap repo à jour | [030](./Epic 1/TICKET-030-sync-documentation-roadmap.md) | ✅ Epic 1 |
| **5 — Plans comptables** | PCG + SYSCOHADA structurés, seeders, config métier | [031](./Epic 1/TICKET-031-modele-registre-plans-comptables.md) → [036](./Epic 1/TICKET-036-regles-metier-plan-aware.md) | ✅ Epic 1 (admin UI → Epic 2) |

## Epic 2 — Complétion produit post-MVP (backlog actif)

Version cible : **v2.0.0**. Voir ordre d'exécution dans [STATUS.md](./STATUS.md).

| Axe | Tickets | Focus |
|---|---|---|
| **1 — Documentation & gouvernance** | 042–043 | Sync README, CLAUDE.md, priorités Epic 2 |
| **2 — UI Paramètres société** | 044–047 | Page admin, api.service, menu, PDF ↔ BDD |
| **3 — UI Lettrage comptable** | 048–050 | Page GL, api.service, création/délettrage |
| **4 — Matrice audit complète** | 051–056 | FEC, imports, PCG, rapports, enum EXPORT, tests |
| **5 — UI Analytique avancée** | 057–059 | Sections CRUD, répartitions, router_analytique |
| **6 — Admin PCG** | 060–063 | Switch plan, CRUD comptes/TVA, arborescence |
| **Bonus qualité** | 064–065 | E2E frontend CI, validation SYSCOHADA E2E |
| **7 — Sécurité (audit 2026-06-05)** | 066–073 | CORS, erreurs, CSRF, JWT, seed admin, emails, durcissement API/infra |

## Ordre d'exécution recommandé (Epic 2)

```mermaid
flowchart TD
    T042[TICKET-042 Doc sync]
    T043[TICKET-043 Priorités Epic 2]
    T044[TICKET-044 UI paramètres société]
    T045[TICKET-045 API paramètres société]
    T046[TICKET-046 Menu paramètres]
    T047[TICKET-047 PDF ↔ BDD]
    T048[TICKET-048 Page lettrage]
    T049[TICKET-049 API lettrage]
    T050[TICKET-050 Actions lettrage]
    T051[TICKET-051 Audit PDF vérif]
    T052[TICKET-052 Audit FEC]
    T053[TICKET-053 Audit imports/PCG]
    T054[TICKET-054 Audit rapports]
    T055[TICKET-055 Enum EXPORT UI]
    T056[TICKET-056 Tests audit]
    T057[TICKET-057 Sections analytiques]
    T058[TICKET-058 Répartitions analytiques]
    T059[TICKET-059 API analytique avancée]
    T060[TICKET-060 Switch plan PCG]
    T061[TICKET-061 CRUD comptes GL]
    T062[TICKET-062 CRUD taux TVA]
    T063[TICKET-063 Arborescence PCG admin]
    T064[TICKET-064 E2E CI frontend]
    T065[TICKET-065 Validation SYSCOHADA E2E]

    T042 --> T043
    T043 --> T044 --> T045 --> T046 --> T047
    T047 --> T048 --> T049 --> T050
    T047 --> T051 --> T052 --> T053 --> T054 --> T055 --> T056
    T050 --> T057 --> T058 --> T059
    T059 --> T060 --> T061 --> T062 --> T063
    T063 --> T064 --> T065
```

## Dépendances backend (Epic 1 → Epic 2)

Les tickets Epic 2 consomment les APIs livrées en Epic 1 :

| Ticket Epic 2 | API backend (Epic 1) |
|---|---|
| 044–047 | `router_parametres_societe.py` (028), PDF service |
| 048–050 | `router_lettrage.py` |
| 051–056 | `audit_service.py` (002, 040) |
| 057–059 | `router_analytique.py`, comptes/axes existants |
| 060–063 | `router_pcg.py` (031–036) |

## Statistiques

| État | Nombre |
|---|---|
| Epic 1 archivé (001–041) | 41 |
| Epic 2 backlog actif (042–065) | 24 |
| **Total roadmap** | **65** |

## Déploiement migrations (PostgreSQL)

Chaîne Alembic : `0001` → `0002` → (`0003`→`0004`→`0005` **et** `0ccdeae0814c`) → `0006` → `0007` → `0008` → **`0009`**.

```powershell
cd backend
python -m alembic current
python -m alembic heads          # doit afficher une seule tête : 0009
python -m alembic upgrade head
python -m alembic downgrade -1
```

**Nouvelle installation** : `upgrade head` crée toutes les tables/colonnes ; le seed `main.py` crée `admin@syscora.com` avec `is_email_verified=true`.

Variables : `DATABASE_URL` dans `backend/.env`.

## Phase 5 — Plans comptables (Epic 1 livré)

Voir [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md).

Administration UI plan (switch, CRUD) → tickets Epic 2 **060–063**.
