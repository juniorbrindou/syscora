# Epic 4 — Répartition analytique automatique

**Version :** `v4.0.0` · **Statut :** ✅ livré  
Plan → [STATUS.md](../STATUS.md) · Architecture → [ARCHITECTURE-REPARTITION-AUTO.md](./ARCHITECTURE-REPARTITION-AUTO.md)  
Guide utilisateur → [Docs/GUIDE-REPARTITION-AUTO.md](../../Docs/GUIDE-REPARTITION-AUTO.md)

## Index Epic 4 (102–115)

| # | Fichier | Statut |
|---|---|---|
| 102 | [Architecture doc Epic 4](./TICKET-102-architecture-doc-epic4-repartition-auto.md) | ✅ livré |
| 103 | [Roadmap Epic 4](./TICKET-103-doc-roadmap-epic4-priorites.md) | ✅ livré |
| 104 | [Modèle DB règles](./TICKET-104-modele-db-regles-repartition.md) | ✅ livré |
| 105 | [API CRUD règles](./TICKET-105-api-crud-regles-repartition.md) | ✅ livré |
| 106 | [Moteur service](./TICKET-106-moteur-repartition-auto-service.md) | ✅ livré |
| 107 | [API simulation/exécution](./TICKET-107-api-simulation-execution-repartition.md) | ✅ livré |
| 108 | [Seed démo](./TICKET-108-seed-demo-regles-repartition.md) | ✅ livré |
| 109 | [api.service frontend](./TICKET-109-frontend-api-service-regles-repartition.md) | ✅ livré |
| 110 | [UI CRUD règles](./TICKET-110-ui-crud-regles-repartition.md) | ✅ livré |
| 111 | [UI simulation](./TICKET-111-ui-simulation-preview-repartition.md) | ✅ livré |
| 112 | [UI exécution & historique](./TICKET-112-ui-execution-historique-repartition.md) | ✅ livré |
| 113 | [Tests pytest](./TICKET-113-tests-pytest-repartition-auto.md) | ✅ livré |
| 114 | [Tests E2E Playwright](./TICKET-114-tests-e2e-playwright-repartition-auto.md) | ✅ livré |
| 115 | [Tag v4.0.0 release](./TICKET-115-tag-v4-release-github.md) | ✅ livré |

## Livrables clés

- Backend : `repartition_auto_service.py`, `router_regles_repartition.py`, migration `0011_regles_repartition_auto.py`
- Frontend : page `/regles-repartition`, méthodes `api.service.ts`
- Tests : `test_repartition_auto_service.py`, `test_regles_repartition_api.py`, `e2e/repartition-auto.spec.ts`
