# TICKET-059 — api.service router analytique avancé

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Analytique |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-057](./TICKET-057-ui-crud-sections-analytiques.md) · [TICKET-058](./TICKET-058-ui-repartitions-analytiques.md) |

## Contexte

`router_analytique.py` expose sections et répartitions non branchées dans `api.service.ts` (seuls comptes, axes et écritures de base le sont).

## Objectif

Compléter le service API frontend pour sections analytiques et répartitions.

## Critères d'acceptation

- [ ] Sections : list, create, update, delete
- [ ] Répartitions : get by ecriture_id, create, update (selon routes backend)
- [ ] Types TS alignés sur `schemas.SectionResponse`, `RepartitionResponse`
- [ ] TICKET-057 et 058 consomment ces méthodes exclusivement

## Definition of Done

- Pas d'URL `/api/sections` en dur dans les composants

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
