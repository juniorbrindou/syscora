# TICKET-045 — api.service.ts paramètres société

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Paramétrage |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-044](./TICKET-044-ui-page-parametres-societe.md) · [Epic 1/028](../Epic 1/TICKET-028-parametres-societe.md) |

## Contexte

Le service `api.service.ts` n'expose pas encore les méthodes pour `GET/PUT /api/parametres-societe`. Le modèle TypeScript correspondant est absent ou incomplet.

## Objectif

Brancher `frontend/src/app/services/api.service.ts` sur l'API paramètres société avec types alignés sur `schemas.ParametresSocieteResponse` / `ParametresSocieteUpdate`.

## Critères d'acceptation

- [ ] Interface `ParametresSociete` dans `frontend/src/app/models/index.ts`
- [ ] `getParametresSociete(): Observable<ParametresSociete>`
- [ ] `updateParametresSociete(payload): Observable<ParametresSociete>`
- [ ] Page TICKET-044 consomme ces méthodes (pas d'appels HTTP directs dans le composant)
- [ ] Gestion 403 pour rôle non-admin testée manuellement

## Definition of Done

- Types stricts ; pas de `any` sur le payload

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
- `frontend/src/app/pages/parametres-societe/`
