# TICKET-057 — UI CRUD sections analytiques

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Analytique |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | Pages axes/comptes analytiques existantes · `router_analytique.py` |

## Contexte

Le backend expose CRUD sections via `GET/POST/PUT/DELETE /api/sections` (`router_analytique.py`). Le frontend gère comptes et axes analytiques mais pas les **sections** rattachées à un axe.

## Objectif

Page ou panneau **Sections analytiques** : liste par axe, création, édition, suppression.

## Critères d'acceptation

- [ ] Liste paginée filtrable par `axe_id`
- [ ] Formulaire : code, libellé, axe parent (select)
- [ ] Validation unicité code (erreur 400 affichée)
- [ ] Suppression avec confirmation (permission analytique.write)
- [ ] Entrée menu Paramétrage ou sous-menu Axes

## Definition of Done

- CRUD complet testé manuellement contre API existante

## Fichiers impactés

- `frontend/src/app/pages/sections/` (nouveau) ou extension `axes/`
- `frontend/src/app/app.routes.ts`
- `backend/router_menu.py`
