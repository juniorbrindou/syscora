# Roadmap tickets — Phases 1 à 5

Plan de travail post–Phase 2 backend (terminée et archivée dans [DAM/](./DAM/)).  
**Backlog actif :** [STATUS.md](./STATUS.md)

## Vue par phase

| Phase | Objectif | Tickets | Priorité dominante |
|---|---|---|---|
| **1 — Core & auth** | BDD alignée, emails, parcours auth complet | [011](./TICKET-011-migration-email-verified.md) → [013](./TICKET-013-auth-frontend-e2e.md) | P1 |
| **3 — Frontend (en cours)** | Brancher l’UI sur les APIs backend livrées | [014](./TICKET-014-ui-pdf-factures.md) → [024](./TICKET-024-ux-permissions-dark-responsive.md) | P1–P2 |
| **4 — Qualité & ops** | Tests stables, CI, observabilité | [025](./TICKET-025-pytest-conftest-stable.md) → [027](./TICKET-027-logs-structure.md) | P2 |
| **Backend polish** | Finesse métier restante | [028](./TICKET-028-parametres-societe.md), [029](./TICKET-029-budget-analytique-complet.md) | P3 |
| **Documentation** | Roadmap repo à jour | [030](./TICKET-030-sync-documentation-roadmap.md) | P3 |
| **5 — Plans comptables (démarrée)** | PCG + SYSCOHADA structurés, seeders, config métier | [031](./TICKET-031-modele-registre-plans-comptables.md) → [036](./TICKET-036-regles-metier-plan-aware.md) | P1–P2 |

## Ordre d'exécution recommandé

```mermaid
flowchart TD
    T011[TICKET-011 Migration BDD]
    T012[TICKET-012 Email SMTP]
    T013[TICKET-013 Auth UI E2E]
    T025[TICKET-025 Pytest stable]
    T014[TICKET-014 PDF UI]
    T015[TICKET-015 Audit UI]
    T016[TICKET-016 Trésorerie UI]
    T017[TICKET-017 Rapprochement UI]
    T018[TICKET-018 Périodes UI]
    T019[TICKET-019 Révisions budget UI]
    T020[TICKET-020 Paiements UI]
    T021[TICKET-021 Dashboard ECharts]
    T022[TICKET-022 PCG + saisie GL]
    T023[TICKET-023 Rapports FEC UI]
    T024[TICKET-024 UX transversal]
    T026[TICKET-026 CI/CD]
    T027[TICKET-027 Logs]
    T028[TICKET-028 Paramètres société]
    T029[TICKET-029 Budget analytique]
    T030[TICKET-030 Doc roadmap]

    T011 --> T012 --> T013
    T011 --> T025
    T013 --> T014
    T016 --> T017
    T025 --> T026
    T014 --> T023
```

## Dépendances backend (DAM)

Les tickets Phase 3 consomment les APIs livrées en Phase 2 :

| Ticket UI | API backend (DAM) |
|---|---|
| 014 | TICKET-001 PDF |
| 015 | TICKET-002 Audit |
| 016–017 | TICKET-005, TICKET-006 |
| 018 | TICKET-003, TICKET-010 |
| 019 | TICKET-004, TICKET-007 |
| 020 | Paiements + facturation DAM |

## Statistiques

| État | Nombre |
|---|---|
| Phase 2 archivée (DAM) | 10 |
| Backlog actif (011–030) | 20 |
| **Total roadmap** | **30** |

## Déploiement migrations (PostgreSQL)

Chaîne Alembic : `0001` → `0002` → (`0003`→`0004`→`0005` **et** `0ccdeae0814c`) → `0006` → `0007` → `0008` → **`0009`**.

```powershell
cd backend
# Vérifier l'état
python -m alembic current
python -m alembic heads          # doit afficher une seule tête : 0009

# Appliquer toutes les migrations
python -m alembic upgrade head

# Rollback de la dernière migration
python -m alembic downgrade -1
```

**Nouvelle installation** : `upgrade head` crée toutes les tables/colonnes ; le seed `main.py` crée `admin@syscora.com` avec `is_email_verified=true`.

**Base existante** : après `0006`, les utilisateurs `role=admin` sont marqués vérifiés ; les autres restent `false` jusqu'à validation email.

Variables : `DATABASE_URL` dans `backend/.env` (ex. `postgresql://user:pass@localhost:5432/syscora`).

## Phase 5 — Plans comptables

Voir [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md).

| Ordre | Ticket | Livrable |
|---|---|---|
| 1 | 031 | Registre plans + hiérarchie comptes |
| 2 | 032 | Module seeders modulaire |
| 3 | 033 / 034 | Charts YAML PCG et SYSCOHADA V1 (parallélisable) |
| 4 | 035 | PlanCompteConfig (comptes système) |
| 5 | 036 | Règles métier plan-aware |
| → | 022 | UI arborescence (après 036) |
