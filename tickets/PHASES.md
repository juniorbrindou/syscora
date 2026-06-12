# Roadmap tickets — Epic 1–6 (livrés) · **Epic 7 (actif)**

**Epic 1 — MVP v1.0.0** : terminé, archivé dans [Epic 1/](./Epic%201/) (001–041, tag `v1.0.0`).  
**Epic 2 — Complétion produit post-MVP** : terminé, archivé dans [Epic 2/](./Epic%202/) (042–073, tag `v2.0.0`).  
**Epic 3 — Entreprise & montée en charge** : terminé, archivé dans [Epic 3/](./Epic%203/) (074–101, tag `v3.0.0`).  
**Epic 4 — Répartition analytique automatique** : livré v4.0.0 → [Epic 4/](./Epic%204/)  
**Epic 5 — Reporting analytique & Clôture d'exercice** : livré v5.0.0 → [Epic 5/](./Epic%205/) (117–138, tag `v5.0.0`)  
**Epic Fix 1 — Correctifs post-v4.0.0** : backlog actif → [STATUS.md](./STATUS.md) · tickets **116+** · [Epic Fix 1/](./Epic%20Fix%201/)  
**Epic 6 — Sécurité, Qualité & Infrastructure** : livré v6.0.0 → [Epic 6/](./Epic%206/) (139–155, tag `v6.0.0`)  
**Epic 7 — Cycle de vente & facturation électronique** : backlog actif → [Epic 7/](./Epic%207/) (156–173, cible `v7.0.0`)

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

## Epic 5 — Reporting analytique avancé & Clôture d'exercice v5.0.0 (livré)

Version cible : **v5.0.0**. Architecture → [Epic 5/ARCHITECTURE-REPORTING-CLOTURE.md](./Epic%205/ARCHITECTURE-REPORTING-CLOTURE.md).

| Phase | Axe | Tickets | Focus |
|---|---|---|---|
| **1 — Architecture** | Doc & gouvernance | 117–118 | PRD, architecture entités, roadmap |
| **2 — Backend clôture** | Clôture d'exercice | 119–121 | ExerciceComptable, service clôture, API REST |
| **3 — Backend rapports** | Rapports analytiques | 122–124 | P&L par axe/section, balance, budget/réel multi-périodes |
| **4 — Backend exports** | Exports | 125 | openpyxl Excel + CSV UTF-8 BOM |
| **5 — Backend avoirs/relances** | Cycle facturation | 126–127 | Avoirs (crédit notes), relances clients email |
| **6 — Frontend clôture** | UI wizard | 128–129 | api.service + wizard 3 étapes |
| **7 — Frontend rapports** | UI analytique | 130–132 | P&L, balance, budget/réel + graphiques ECharts |
| **8 — Frontend exports** | Composant export | 133 | ExportButtonComponent réutilisable |
| **9 — Frontend avoirs/relances** | UI facturation | 134–135 | Avoirs depuis facture, relances niveaux 1–3 |
| **10 — Qualité & release** | Tests & v5.0.0 | 136–138 | pytest, Playwright, tag release |

### Ordre d'exécution recommandé (Epic 5)

```mermaid
flowchart TD
    T117[117 Architecture doc]
    T118[118 Roadmap Epic 5]
    T119[119 Modèle DB]
    T120[120 Service clôture]
    T121[121 API clôture]
    T122[122 API P&L]
    T123[123 API balance]
    T124[124 API budget/réel]
    T125[125 Export Excel/CSV]
    T126[126 API avoirs]
    T127[127 API relances]
    T128[128 api.service clôture]
    T129[129 UI wizard clôture]
    T130[130 api.service rapports]
    T131[131 UI P&L + balance]
    T132[132 UI budget/réel]
    T133[133 UI exports]
    T134[134 UI avoirs]
    T135[135 UI relances]
    T136[136 Tests pytest]
    T137[137 Tests E2E]
    T138[138 Tag v5.0.0]

    T117 --> T118
    T117 --> T119 --> T120 --> T121
    T119 --> T122 --> T123
    T122 --> T124
    T123 --> T125
    T124 --> T125
    T119 --> T126
    T119 --> T127
    T121 --> T128 --> T129
    T125 --> T130 --> T131 --> T132
    T125 --> T133
    T130 --> T133
    T126 --> T134
    T130 --> T134
    T127 --> T135
    T134 --> T135
    T121 --> T136
    T122 --> T136
    T123 --> T136
    T124 --> T136
    T125 --> T136
    T126 --> T136
    T127 --> T136
    T129 --> T137
    T131 --> T137
    T132 --> T137
    T133 --> T137
    T134 --> T137
    T135 --> T137
    T136 --> T137
    T136 --> T138
    T137 --> T138
```

### Dépendances Epic 4 → Epic 5

| Ticket Epic 5 | Base existante |
|---|---|
| 119–121 | `PeriodeComptable`, `EcritureGrandLivre`, `Journal` (Epic 1) |
| 122–124 | `EcritureAnalytique`, `RepartitionAnalytique`, `RegleRepartition` (Epics 2–4) |
| 125 | Tous les routers existants (GET endpoints) |
| 126–127 | `Facture`, `LigneFacture`, `Tiers`, `email_service` (Epics 1–2) |
| 128–135 | Tous les services backend ci-dessus |
| 136–137 | Pattern tests 087 (isolation), 088/064 (E2E), 113–114 (pytest+Playwright) |

## Epic 6 — Sécurité, Qualité & Infrastructure v6.0.0 (livré)

Version : **v6.0.0** (tag posé le 2026-06-12). Architecture → [Epic 6/ARCHITECTURE-SECURITE-QUALITE.md](./Epic%206/ARCHITECTURE-SECURITE-QUALITE.md).

| Phase | Axe | Tickets | Focus |
|---|---|---|---|
| **1 — Architecture** | Doc & gouvernance | 139–140 | PRD, roadmap, documentation décisions |
| **2 — Sécurité critique** | Failles P1 | 141–144 | SECRET_KEY, sessionStorage, refresh loop, permissions |
| **3 — Backend qualité** | Robustesse | 145–147 | Atomicité DB, logs scrubbing, pagination |
| **4 — Frontend qualité** | Memory leaks & UX | 148–150 | takeUntilDestroyed, forkJoin, refactor modales |
| **5 — Infrastructure** | Production-readiness | 151–153 | Docker workers/healthcheck, Nginx security, backup |
| **6 — Qualité & release** | Tests & v6.0.0 | 154–155 | Tests sécurité pytest+E2E, tag release |

### Ordre d'exécution recommandé (Epic 6)

```mermaid
flowchart TD
    T139[139 Architecture doc]
    T140[140 Roadmap Epic 6]
    T141[141 SECRET_KEY validation]
    T142[142 sessionStorage → signals]
    T143[143 Fix refresh token loop]
    T144[144 PermissionChecker routes]
    T145[145 Atomicité DB]
    T146[146 Logs scrubbing]
    T147[147 Pagination queries]
    T148[148 takeUntilDestroyed]
    T149[149 forkJoin + validators]
    T150[150 Refactor factures.ts]
    T151[151 Docker healthchecks]
    T152[152 Nginx security]
    T153[153 Backup PostgreSQL]
    T154[154 Tests sécurité]
    T155[155 Tag v6.0.0]

    T139 --> T140
    T140 --> T141
    T140 --> T142
    T140 --> T143
    T140 --> T144
    T141 --> T145
    T144 --> T145
    T145 --> T146
    T146 --> T147
    T142 --> T148
    T148 --> T149
    T149 --> T150
    T147 --> T151
    T151 --> T152
    T152 --> T153
    T143 --> T154
    T144 --> T154
    T150 --> T154
    T153 --> T154
    T154 --> T155
```

### Dépendances Epic 5 → Epic 6

| Ticket Epic 6 | Base existante |
|---|---|
| 141–144 | Backend auth + middleware existants (Epics 1–3) |
| 145 | `router_parametres_societe.py`, `router_factures.py`, `router_users.py` |
| 146 | Logging FastAPI existant |
| 147 | `router_avoirs.py`, `router_relances.py`, `export_service.py` (Epic 5) |
| 148–150 | Composants Angular existants (Epics 3–5) |
| 151–153 | `docker-compose.yml`, `Dockerfile`, `nginx.conf` |
| 154 | Tests existants + patterns conftest |

## Epic 7 — Cycle de vente & facturation électronique v7.0.0 (actif)

Version cible : **v7.0.0**. Index → [Epic 7/README.md](./Epic%207/README.md).
Contexte réglementaire : réforme facturation électronique FR — réception obligatoire **septembre 2026**, Factur-X requis.

| Phase | Axe | Tickets | Focus |
|---|---|---|---|
| **1 — Architecture** | Doc & gouvernance | 156–157 | PRD, roadmap, décisions structurantes |
| **2 — Backend articles** | Catalogue | 158 | Modèle `Article`, API CRUD, permissions |
| **3 — Backend devis** | Cycle de vente | 159–160 | Workflow statuts, PDF, conversion devis → facture |
| **4 — Backend récurrentes** | Abonnements | 161–162 | Modèles récurrents, scheduler + advisory lock |
| **5 — Backend pièces jointes** | GED légère | 163 | Upload sécurisé polymorphe (factures, GL, devis, avoirs) |
| **6 — Backend Factur-X** | E-invoicing | 164 | PDF/A-3 + XML EN 16931, champs légaux |
| **7 — Frontend** | UI 5 blocs | 165–170 | Pages articles/devis/récurrentes, composant PJ, Factur-X, menu |
| **8 — Qualité & release** | Tests & v7.0.0 | 171–173 | Pytest (≥ 30 tests), Playwright (3 specs), tag release |

### Ordre d'exécution recommandé (Epic 7)

```mermaid
flowchart TD
    T156[156 Architecture doc] --> T157[157 Roadmap]
    T157 --> T158[158 Articles API]
    T158 --> T159[159 Devis API + workflow]
    T159 --> T160[160 PDF + conversion]
    T158 --> T161[161 Récurrentes API]
    T161 --> T162[162 Scheduler]
    T159 --> T163[163 Pièces jointes]
    T157 --> T164[164 Factur-X]
    T160 --> T165[165 api.service + interfaces]
    T162 --> T165
    T163 --> T165
    T164 --> T165
    T165 --> T166[166 UI articles + picker]
    T166 --> T167[167 UI devis]
    T166 --> T168[168 UI récurrentes]
    T167 --> T169[169 UI pièces jointes]
    T167 --> T170[170 UI Factur-X + menu]
    T168 --> T170
    T169 --> T171[171 Tests pytest]
    T170 --> T171
    T171 --> T172[172 Tests E2E]
    T172 --> T173[173 Tag v7.0.0]
```

### Dépendances Epic 6 → Epic 7

| Ticket Epic 7 | Base existante |
|---|---|
| 158–161 | Patterns CRUD facturation (Epics 2–5), `PermissionChecker` (144) |
| 160 | `pdf_service.py`, atomicité transactions (145) |
| 162 | gunicorn 4 workers (151) — impose l'advisory lock PostgreSQL |
| 163 | Pattern upload logo + atomicité fichier/DB (145), backup (153) |
| 164 | `generate_facture_pdf`, `ParametresSociete` (SIRET/TVA déjà en base) |
| 166–170 | Composants standalone extraits (150), `takeUntilDestroyed` (148), forkJoin (149) |
| 171–172 | `conftest.py`, helpers Playwright (154) |

## Statistiques

| État | Nombre |
|---|---|
| Epic 1 archivé (001–041) | 41 |
| Epic 2 archivé (042–073) | 32 |
| Epic 3 archivé (074–101) | 28 |
| Epic 4 archivé (102–115) | 14 |
| Epic Fix 1 actif (116+) | 1 en cours |
| **Epic 5 livré (117–138, tag v5.0.0)** | **22** |
| **Epic 6 livré (139–155, tag v6.0.0)** | **17** |
| **Epic 7 actif (156–173, cible v7.0.0)** | **0/18 livrés** |
| **Total roadmap features** | **172** |
| **Total avec Fix 1** | **173+** |

## Epic Fix 1 — Correctifs post-v4.0.0 (backlog actif)

Version cible : **v4.0.x** (patch). Index → [Epic Fix 1/README.md](./Epic%20Fix%201/README.md).

| Règle | Détail |
|---|---|
| Granularité | 1 bug utilisateur = 1 ticket (116, 117, …) |
| Fichiers actifs | `tickets/TICKET-NNN-*.md` à la racine |
| Archivage | `tickets/Epic Fix 1/` une fois `terminé` |
| Modèle | [TEMPLATE-FIX.md](./Epic%20Fix%201/TEMPLATE-FIX.md) |

## Déploiement migrations (PostgreSQL)

Chaîne Alembic : `0001` → … → `0011_regles_repartition_auto` → `0012_exercice_avoir_relance` (Epic 5) → **`0013_articles` → `0014_devis` → `0015_factures_recurrentes` → `0016_pieces_jointes` → `0017_facturx_champs_legaux`** (Epic 7, planifiées).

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
