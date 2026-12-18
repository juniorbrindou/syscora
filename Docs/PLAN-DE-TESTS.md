# Plan de tests Syscora — 3 niveaux

| Niveau | Où | Lancer | Base |
|---|---|---|---|
| Unitaire backend | `backend/tests/unit/` | `pytest tests/unit` | aucune |
| Unitaire frontend | `frontend/src/app/**/*.spec.ts` | `npm test` | aucune |
| Intégration | `backend/tests/integration/` (+ `test_scenario_complet.py`, `test_epic5_integration.py`) | `pytest tests/integration` | SQLite mémoire, API réelle |
| End-to-end | `frontend/e2e/` | `npx playwright test` | SQLite fichier, navigateur réel |

Prérequis pytest : `ADMIN_INITIAL_PASSWORD=x` (le seul échec restant en local, `test_tenant_isolation`, attend un PostgreSQL protégé par mot de passe).
Prérequis e2e : `python` avec les dépendances du backend dans le `PATH` (le `webServer` lance uvicorn).
L'API limite les connexions à 5/min : les e2e réutilisent une session (`e2e/helpers.ts`).

## Scénarios → fichiers

| # | Scénario | Unitaire | Intégration | E2E |
|---|---|---|---|---|
| 1 | Cycle de vente complet | | `test_scenario_complet.py` | `parcours-compta.spec.ts` |
| 2 | Cycle d'achat | | `integration/test_achats_tva.py` | |
| 3 | Intégrité comptable | `unit/test_unit_comptabilite.py` | `integration/test_integrite_concurrence.py` | `parcours-compta.spec.ts` (écriture déséquilibrée) |
| 4 | Périodes, clôture, exercice N+1 | `unit/test_unit_comptabilite.py` (bornes) | `integration/test_cloture_periodes.py` | `cloture-exercice.spec.ts` |
| 5 | TVA | `utils.spec.ts` (taux par défaut) | `integration/test_achats_tva.py` | |
| 6 | Plans comptables, devise | `unit/test_unit_comptabilite.py` | `integration/test_documents_plans.py` | |
| 7 | Analytique, répartition | `test_repartition_auto_service.py` | `test_analytique.py`, `test_regles_repartition_api.py` | `repartition-auto.spec.ts`, `rapports-analytiques.spec.ts` |
| 8 | Trésorerie, imports, rapprochement | `unit/test_unit_services.py` | `integration/test_tresorerie_import.py` | |
| 9 | Droits et sécurité | `unit/test_unit_comptabilite.py` (matrice) | `integration/test_droits_securite.py` | `securite-roles.spec.ts`, `security-permissions.spec.ts` |
| 10 | Multi-sociétés | | `test_tenant_isolation.py` | `multitenant.spec.ts` |
| 11 | Documents (PDF, FEC, exports, Factur-X) | | `integration/test_documents_plans.py`, `test_facturx.py` | `pieces-jointes-facturx.spec.ts` |
| 12 | Récurrence, devis, relances | `unit/test_unit_services.py` | `integration/test_ventes_recurrence_relances.py` | `devis.spec.ts`, `relances.spec.ts`, `articles-recurrentes.spec.ts` |
| 13 | Affichage 375 px | `mobile-tables.spec.ts` | | `mobile-375.spec.ts` (26 écrans) |
| 14 | Robustesse (annulations, doubles règlements) | | `integration/test_integrite_concurrence.py` | |

## Écarts connus (non traités)
- La concurrence réelle (deux requêtes simultanées sur la même facture) n'est pas testée : SQLite en mémoire ne la reproduit pas. À couvrir sur PostgreSQL.
- `avoirs`, `relances`, `repartition-auto`, `rapports-analytiques` (e2e) dépendent des données de démo PCG, qui ne sont plus semées depuis que le plan par défaut est SYSCOHADA (`seeders/orchestrator.py:184`).
- `multitenant.spec.ts` (SuperAdmin), `security-permissions.spec.ts` (en-têtes Nginx, `/health/disk`) et trois tests Epic 7 (`articles-recurrentes`, `devis`, `pieces-jointes-facturx`) échouaient avant ce travail ou dépendent de Nginx.
