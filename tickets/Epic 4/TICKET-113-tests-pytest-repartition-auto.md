# TICKET-113 — Tests pytest moteur & API répartition auto

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 4 — Qualité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Tests |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-107, TICKET-108 |

## Contexte

Matrice de tests garantissant la fiabilité comptable du moteur (montants, arrondis, idempotence).

## Objectif

Suite pytest consolidée :

| Fichier | Cas |
|---|---|
| `test_repartition_auto_service.py` | Arrondi, FIXE, PROPORTIONNEL, période clôturée |
| `test_regles_repartition_api.py` | CRUD + validation |
| `test_repartition_auto_execution.py` | Simuler vs exécuter, rollback, idempotence |
| `test_repartition_auto_audit.py` | Entrées audit générées |

Intégration CI : job pytest existant doit rester vert.

## Critères d'acceptation

- [ ] ≥ 25 tests nouveaux Epic 4
- [ ] Couverture cas arrondi 10.00 / 3 lignes 33.33 %
- [ ] Test isolation tenant : règle tenant A invisible tenant B (réutiliser pattern 087)
- [ ] `pytest tests/ -q` vert en local et CI

## Definition of Done

- Aucun test flaky ; fixtures `conftest.py` étendues si besoin

## Fichiers impactés

- `backend/tests/test_repartition_auto_*.py`
- `backend/tests/conftest.py`
- `.github/workflows/ci.yml` (si job séparé requis)
