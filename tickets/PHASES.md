# Roadmap tickets — Epic 1 (livré) · Epic 2 (livré) · Epic 3 (livré) · Epic 4 (livré) · **Fix 1 (actif)**

**Epic 1 — MVP v1.0.0** : terminé, archivé dans [Epic 1/](./Epic%201/) (001–041, tag `v1.0.0`).  
**Epic 2 — Complétion produit post-MVP** : terminé, archivé dans [Epic 2/](./Epic%202/) (042–073, tag `v2.0.0`).  
**Epic 3 — Entreprise & montée en charge** : terminé, archivé dans [Epic 3/](./Epic%203/) (074–101, tag `v3.0.0`).  
**Epic 4 — Répartition analytique automatique** : livré v4.0.0 → [Epic 4/](./Epic%204/)  
**Epic Fix 1 — Correctifs post-v4.0.0** : backlog actif → [STATUS.md](./STATUS.md) · tickets **116+** · [Epic Fix 1/](./Epic%20Fix%201/)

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

## Epic 2 — Complétion produit post-MVP (livré v2.0.0)

Version cible : **v2.0.0** (livré). Voir [Epic 2/](./Epic%202/).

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

## Epic 3 — Entreprise & montée en charge v3.0.0 (livré)

Version cible : **v3.0.0**. Architecture → [Epic 3/ARCHITECTURE-MULTITENANT.md](./Epic%203/ARCHITECTURE-MULTITENANT.md).

| Phase | Axe | Tickets | Focus |
|---|---|---|---|
| **1 — Fondation tenant** | Master DB + Registry + Auth | 074–080 | Table Tenant, JWT étendu, middleware routing, CLI admin |
| **2 — Isolation données** | Refactoring backend + migrations | 081–088 | Engine factory, seeders, 21 routers, tests isolation |
| **3 — Frontend multi-tenant** | UI tenant-aware | 089–094 | Login sélecteur, intercepteur, SuperAdmin, wizard |
| **4 — Industrialisation prod** | Rate limit, logs, backup, déploiement | 095–101 | Redis, Prometheus, Docker prod, runbook, tag v3.0.0 |

### Ordre d'exécution recommandé (Epic 3)

```mermaid
flowchart TD
    T074[074 Architecture doc]
    T075[075 Master DB Tenant]
    T076[076 TenantRegistry service]
    T077[077 Auth JWT tenant_slug]
    T078[078 Middleware TenantRouter]
    T079[079 Repository fichiers tenant]
    T080[080 CLI admin tenant]
    T081[081 Refactor database.py factory]
    T082[082 Refactor seeders par tenant]
    T083[083 Refactor 21 routers]
    T084[084 Refactor services fichiers/emails]
    T085[085 Migration Alembic per-tenant]
    T086[086 Migration données Tenant 1]
    T087[087 Tests isolation]
    T088[088 Tests E2E Playwright]
    T089[089 Login sélecteur tenant]
    T090[090 Intercepteur Angular]
    T091[091 SuperAdmin dashboard]
    T092[092 Wizard création tenant]
    T093[093 Paramètres société tenant]
    T094[094 Indicateur tenant shell]
    T095[095 Rate limit Redis]
    T096[096 Logs tenant_slug]
    T097[097 Backup par tenant]
    T098[098 Docker Compose prod]
    T099[099 Documentation runbook]
    T100[100 Prometheus métriques]
    T101[101 Tag v3.0.0]

    T074 --> T075 --> T076 --> T077 --> T078
    T075 --> T079
    T076 --> T080
    T078 --> T081 --> T082 --> T083
    T079 --> T084
    T083 --> T084
    T083 --> T085 --> T086 --> T087 --> T088
    T077 --> T089 --> T090 --> T091 --> T092
    T090 --> T093
    T090 --> T094
    T095 --> T096
    T079 --> T097
    T095 --> T098
    T097 --> T099
    T098 --> T099
    T096 --> T100
    T088 --> T101
    T092 --> T101
    T099 --> T101
    T100 --> T101
```

### Dépendances Epic 2 → Epic 3

| Ticket Epic 3 | Base Epic 2 réutilisée |
|---|---|
| 077–078 | `auth.py` JWT + cookies (066–069) |
| 083 | 21 routers existants (042–063) |
| 084 | `pdf_service.py` (001), `email_service.py` |
| 085 | Migrations Alembic 0001–0010 |
| 088 | Suite Playwright CI (064–065) |
| 095 | Rate limiting in-memory (auth.py) |

## Epic 4 — Répartition analytique automatique v4.0.0 (livré)

Version cible : **v4.0.0**. Architecture → [Epic 4/ARCHITECTURE-REPARTITION-AUTO.md](./Epic%204/ARCHITECTURE-REPARTITION-AUTO.md) (ticket 102).

| Phase | Axe | Tickets | Focus |
|---|---|---|---|
| **1 — Architecture** | Doc & gouvernance | 102–103 | Modèle règles, roadmap, STATUS |
| **2 — Backend** | Moteur d'allocation | 104–108 | BDD, CRUD, service, exécution, seed |
| **3 — Frontend** | Paramétrage & pilotage | 109–112 | api.service, CRUD, simulation, historique |
| **4 — Qualité & release** | Tests & v4.0.0 | 113–115 | pytest, Playwright, tag release |

### Ordre d'exécution recommandé (Epic 4)

```mermaid
flowchart TD
    T102[102 Architecture doc]
    T103[103 Roadmap Epic 4]
    T104[104 Modèle DB]
    T105[105 API CRUD]
    T106[106 Moteur service]
    T107[107 API simuler/exécuter]
    T108[108 Seed démo]
    T109[109 api.service]
    T110[110 UI CRUD]
    T111[111 UI simulation]
    T112[112 UI exécution]
    T113[113 Tests pytest]
    T114[114 Tests E2E]
    T115[115 Tag v4.0.0]

    T102 --> T103
    T102 --> T104 --> T105 --> T106 --> T107
    T105 --> T108
    T107 --> T109 --> T110 --> T111 --> T112
    T107 --> T113
    T108 --> T113
    T112 --> T114
    T108 --> T114
    T113 --> T115
    T114 --> T115
```

### Dépendances Epic 3 → Epic 4

| Ticket Epic 4 | Base existante |
|---|---|
| 104–107 | `RepartitionAnalytique`, `router_analytique.py` (Epic 2) |
| 106–107 | `periode_service`, périodes clôturées (Epic 1) |
| 107 | `audit_service.py` (Epic 1–2) |
| 109–112 | UI répartitions manuelles Epic 2 (058) |
| 113–114 | Pattern tests 087 (isolation tenant), 088/064 (E2E) |

## Statistiques

| État | Nombre |
|---|---|
| Epic 1 archivé (001–041) | 41 |
| Epic 2 archivé (042–073) | 32 |
| Epic 3 archivé (074–101) | 28 |
| Epic 4 archivé (102–115) | 14 |
| Epic Fix 1 actif (116+) | 0 (en attente) |
| **Total roadmap features** | **115** |
| **Total avec Fix 1** | **115+** |

## Epic Fix 1 — Correctifs post-v4.0.0 (backlog actif)

Version cible : **v4.0.x** (patch). Index → [Epic Fix 1/README.md](./Epic%20Fix%201/README.md).

| Règle | Détail |
|---|---|
| Granularité | 1 bug utilisateur = 1 ticket (116, 117, …) |
| Fichiers actifs | `tickets/TICKET-NNN-*.md` à la racine |
| Archivage | `tickets/Epic Fix 1/` une fois `terminé` |
| Modèle | [TEMPLATE-FIX.md](./Epic%20Fix%201/TEMPLATE-FIX.md) |

## Déploiement migrations (PostgreSQL)

Chaîne Alembic : `0001` → … → `0009` → **`0011_regles_repartition_auto`**.

```powershell
cd backend
python -m alembic current
python -m alembic heads          # doit afficher une seule tête : 0011_regles_repartition_auto
python -m alembic upgrade head
python -m alembic downgrade -1
```

**Nouvelle installation** : `upgrade head` crée toutes les tables/colonnes ; le seed `main.py` crée `admin@syscora.com` avec `is_email_verified=true`.

Variables : `DATABASE_URL` dans `backend/.env`.

## Phase 5 — Plans comptables (Epic 1 livré)

Voir [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md).

Administration UI plan (switch, CRUD) → tickets Epic 2 **060–063**.
