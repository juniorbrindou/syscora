# TICKET-048 — Page lettrage comptable GL

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Grand livre / Lettrage |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/022](../Epic 1/TICKET-022-ui-pcg-saisie-gl.md) (saisie GL UI) |

## Contexte

Le backend expose `router_lettrage.py` : liste des lignes non lettrées par compte, création et suppression de lettrage. Aucune page frontend ne permet au comptable de visualiser et lettrer manuellement les écritures sur un compte général (ex. 411 client).

## Objectif

Créer une page **Lettrage comptable** (ou panneau intégré au grand livre) permettant de sélectionner un compte général et d'afficher ses lignes d'écriture.

## Critères d'acceptation

- [ ] Route dédiée (ex. `/lettrage`) ou section dans page GL existante
- [ ] Sélecteur de compte général (searchable-select ou filtre PCG)
- [ ] Filtre statut : non lettrées / lettrées / toutes
- [ ] Tableau : référence écriture, date, libellé, débit, crédit, solde cumulé, lettre
- [ ] Permission `grand_livre.read` minimum ; write pour actions lettrage
- [ ] Entrée menu Comptabilité ou Grand livre si pertinent

## Definition of Done

- Page charge des lignes réelles via API (TICKET-049)
- UX cohérente avec trésorerie / GL

## Fichiers impactés

- `frontend/src/app/pages/lettrage/` (nouveau)
- `frontend/src/app/app.routes.ts`
- `backend/router_menu.py` (optionnel)
