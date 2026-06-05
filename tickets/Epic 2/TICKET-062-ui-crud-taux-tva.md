# TICKET-062 — UI CRUD taux TVA admin

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Plan comptable / Facturation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-060](./TICKET-060-ui-switch-plan-pcg-syscohada.md) · `router_pcg.py` |

## Contexte

`GET/POST /api/pcg/tva` gère les taux TVA. Le frontend facturation consomme la liste en lecture ; aucune UI admin ne permet d'ajouter un taux.

## Objectif

Section **Taux TVA** dans paramétrage PCG : liste, création, désactivation si API le permet.

## Critères d'acceptation

- [ ] Tableau taux : code, libellé, taux %, actif
- [ ] Formulaire création via POST `/api/pcg/tva`
- [ ] Liste rafraîchie ; utilisée par page factures (dropdown TVA ticket 039)
- [ ] `api.service.ts` : `createTauxTVA` (+ update si route existe)
- [ ] Admin uniquement

## Definition of Done

- Nouveau taux visible dans dropdown facturation après création

## Fichiers impactés

- `frontend/src/app/pages/pcg/` ou sous-composant `tva-admin`
- `frontend/src/app/services/api.service.ts`
