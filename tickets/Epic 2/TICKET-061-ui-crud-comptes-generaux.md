# TICKET-061 — UI CRUD comptes généraux admin

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Plan comptable |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-060](./TICKET-060-ui-switch-plan-pcg-syscohada.md) · `router_pcg.py` |

## Contexte

L'API expose `POST/PUT /api/pcg/comptes` pour créer et modifier des comptes généraux. La page PCG actuelle est en lecture seule (arborescence classes/comptes).

## Objectif

Permettre à l'admin d'ajouter et modifier des comptes généraux depuis l'UI (formulaire modal ou panneau latéral).

## Critères d'acceptation

- [ ] Bouton « Nouveau compte » (admin)
- [ ] Champs : numero, libellé, type, classe_id, actif
- [ ] Édition inline ou modal sur compte existant
- [ ] Validation erreurs (numéro dupliqué, classe invalide)
- [ ] `api.service.ts` : `createCompteGeneral`, `updateCompteGeneral`
- [ ] Permissions menu `can_write` sur ref pcg

## Definition of Done

- Création compte test visible dans arborescence après refresh

## Fichiers impactés

- `frontend/src/app/pages/pcg/pcg.ts`
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
