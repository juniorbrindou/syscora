# TICKET-109 — api.service règles & exécutions répartition

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 3 — Frontend services |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / API client |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-107 |

## Contexte

Le frontend consomme les APIs via `api.service.ts` (source unique).

## Objectif

Ajouter méthodes typées :

- `getReglesRepartition()`, `getRegleRepartition(id)`, `createRegleRepartition()`, `updateRegleRepartition()`, `deleteRegleRepartition()`
- `simulerRepartition(regleId, params)`, `executerRepartition(regleId, params)`
- `getExecutionsRepartition(regleId)`, `getExecutionDetail(executionId)`

Interfaces TypeScript dans `models/index.ts` : `RegleRepartition`, `RegleRepartitionLigne`, `ExecutionRepartition`, `SimulationPreview`.

## Critères d'acceptation

- [ ] Types alignés schémas backend
- [ ] Gestion erreurs via `api-error.ts` existant
- [ ] Tests Vitest unitaires mock HttpClient (smoke)

## Definition of Done

- Aucun appel HTTP direct hors `api.service.ts` pour ce module

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
