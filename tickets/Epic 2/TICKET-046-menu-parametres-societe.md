# TICKET-046 — Menu paramétrage paramètres société

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Paramétrage / Navigation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-044](./TICKET-044-ui-page-parametres-societe.md) |

## Contexte

Le menu **Paramétrage** (`router_menu.py`) liste PCG, périodes, comptes/axes analytiques, utilisateurs et audit — mais pas les paramètres société.

## Objectif

Ajouter l'entrée de menu **Paramètres société** visible pour les admins, avec permissions cohérentes côté backend menu et route frontend.

## Critères d'acceptation

- [ ] Entrée « Paramètres société » dans `backend/router_menu.py` sous Paramétrage
- [ ] URI `/parametres-societe`, icône et ref dédiés
- [ ] Visible uniquement pour rôle admin (aligné sur `require_admin` API)
- [ ] Route Angular enregistrée et accessible depuis la sidebar
- [ ] Option menu `can_write` correct pour admin

## Definition of Done

- Navigation sidebar → page paramètres sans lien mort

## Fichiers impactés

- `backend/router_menu.py`
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/shell.ts` (si mapping ref)
