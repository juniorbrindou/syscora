# Epic 3 — Entreprise & montée en charge (multi-tenant)

Tickets **terminés** de l'**Epic 3** (074–101) · tag **`v3.0.0`**.

| Ressource | Lien |
|---|---|
| Architecture | [ARCHITECTURE-MULTITENANT.md](./ARCHITECTURE-MULTITENANT.md) |
| Statuts détaillés | [STATUS.md](../STATUS.md) (sections Phase 1–4) |
| Runbook ops | [Docs/RUNBOOK-MULTITENANT.md](../../Docs/RUNBOOK-MULTITENANT.md) |
| Migration v2→v3 | [Docs/migration-v2-to-v3.md](../../Docs/migration-v2-to-v3.md) |

## Phases livrées

| Phase | Tickets | Focus |
|---|---|---|
| **1 — Fondation tenant** | 074–080 | Master DB, registry, JWT tenant, middleware, CLI |
| **2 — Isolation données** | 081–088 | Refactor backend, migrations Alembic, tests isolation, E2E |
| **3 — Frontend multi-tenant** | 089–094 | Login sélecteur, intercepteur, SuperAdmin, wizard |
| **4 — Industrialisation prod** | 095–101 | Redis, logs, backup, Docker prod, Prometheus, release |

## Index tickets

| # | Fichier |
|---|---|
| 074 | [Architecture doc Epic 3](./TICKET-074-architecture-doc-epic3-multitenant.md) |
| 075 | [Master DB Tenant](./TICKET-075-master-db-modele-tenant.md) |
| 076 | [TenantRegistry](./TICKET-076-tenant-registry-service.md) |
| 077 | [Auth JWT tenant_slug](./TICKET-077-auth-jwt-tenant-slug.md) |
| 078 | [Middleware TenantRouter](./TICKET-078-middleware-tenant-router.md) |
| 079 | [Repository fichiers tenant](./TICKET-079-repository-fichiers-tenant.md) |
| 080 | [CLI admin tenant](./TICKET-080-cli-admin-tenant.md) |
| 081 | [Engine factory](./TICKET-081-refactor-database-engine-factory.md) |
| 082 | [Seeders par tenant](./TICKET-082-refactor-seeders-par-tenant.md) |
| 083 | [Routers tenant-aware](./TICKET-083-refactor-routers-db-tenant.md) |
| 084 | [Services métier tenant](./TICKET-084-refactor-services-tenant.md) |
| 085 | [Alembic per-tenant](./TICKET-085-migration-alembic-par-tenant.md) |
| 086 | [Migration données Tenant 1](./TICKET-086-migration-donnees-tenant1.md) |
| 087 | [Tests isolation](./TICKET-087-tests-isolation-tenant.md) |
| 088 | [E2E Playwright multi-tenant](./TICKET-088-tests-e2e-playwright-multitenant.md) |
| 089 | [Login sélecteur tenant](./TICKET-089-frontend-login-selecteur-tenant.md) |
| 090 | [Intercepteur Angular tenant](./TICKET-090-frontend-intercepteur-tenant.md) |
| 091 | [SuperAdmin dashboard](./TICKET-091-frontend-superadmin-dashboard.md) |
| 092 | [Wizard création tenant](./TICKET-092-frontend-wizard-creation-tenant.md) |
| 093 | [Paramètres société tenant](./TICKET-093-frontend-parametres-societe-tenant.md) |
| 094 | [Indicateur tenant shell](./TICKET-094-frontend-indicateur-tenant-shell.md) |
| 095 | [Rate limiting Redis](./TICKET-095-rate-limiting-redis.md) |
| 096 | [Logs structurés tenant](./TICKET-096-logs-structures-tenant.md) |
| 097 | [Backup par tenant](./TICKET-097-backup-automatise-par-tenant.md) |
| 098 | [Docker Compose prod](./TICKET-098-docker-compose-prod-multitenant.md) |
| 099 | [Runbook déploiement](./TICKET-099-documentation-deploiement-runbook.md) |
| 100 | [Prometheus métriques](./TICKET-100-observabilite-metriques-prometheus.md) |
| 101 | [Tag v3.0.0 release](./TICKET-101-tag-v3-release-github.md) |

**28 tickets livrés** — Epic 3 clôturé.
