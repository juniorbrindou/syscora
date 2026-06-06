# TICKET-107 — API simulation & exécution répartition auto

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 2 — Backend API |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-106 |

## Contexte

Le frontend et les intégrations ont besoin d'endpoints pour prévisualiser puis lancer une répartition automatique.

## Objectif

Endpoints dans `router_regles_repartition.py` (ou router dédié exécutions) :

| Méthode | Route | Description |
|---|---|---|
| POST | `/api/regles-repartition/{id}/simuler` | Body : `{ periode_id?, date_debut?, date_fin? }` → preview sans écriture BDD répartition |
| POST | `/api/regles-repartition/{id}/executer` | Même body → exécution persistée |
| GET | `/api/regles-repartition/{id}/executions` | Historique paginé |
| GET | `/api/executions-repartition/{execution_id}` | Détail lignes générées |

Réponse simulation : `{ nb_ecritures_cibles, montant_total, lignes_preview[], warnings[] }`.

## Critères d'acceptation

- [ ] Simulation ne crée pas de `RepartitionAnalytique` en base
- [ ] Exécution crée `ExecutionRepartition` + répartitions liées
- [ ] Permission exécution : `REPARTITION_EXECUTE` (nouveau) ou `ANALYTIQUE_WRITE`
- [ ] Rollback transactionnel si une écriture échoue en batch
- [ ] Tests pytest simulation vs exécution (count repartitions)
- [ ] Audit : action `REPARTITION_AUTO_EXECUTE` avec meta `{ regle_id, nb_ecritures }`

## Definition of Done

- Idempotence : re-exécution même période → skip écritures déjà réparties (warning, pas doublon)

## Fichiers impactés

- `backend/router_regles_repartition.py`
- `backend/permissions.py`
- `backend/audit_service.py`
- `backend/tests/test_repartition_auto_execution.py` (nouveau)
