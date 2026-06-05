# TICKET-063 — UI arborescence hiérarchique PCG admin

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P3 |
| **Statut** | ouvert |
| **Module** | Plan comptable |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-061](./TICKET-061-ui-crud-comptes-generaux.md) · [Epic 1/031](../Epic 1/TICKET-031-modele-registre-plans-comptables.md) |

## Contexte

Le modèle registre plans (031) supporte une hiérarchie comptes (parent/enfant si exposée par API). La page PCG actuelle affiche classes → comptes plats. L'API `GET /pcg/comptes` peut filtrer par classe ; vérifier si hiérarchie parent_id est disponible.

## Objectif

Enrichir l'arborescence PCG pour refléter la hiérarchie réelle (comptes racine / sous-comptes) si l'API le permet ; sinon documenter limite et proposer regroupement visuel par classe.

## Critères d'acceptation

- [ ] Audit API : champs hiérarchie (`parent_id`, niveau) identifiés
- [ ] Arbre nested ou indenté dans page PCG
- [ ] Recherche conserve contexte hiérarchique
- [ ] Compatible switch plan PCG/SYSCOHADA (060)
- [ ] Si API sans hiérarchie : ticket clos avec note « plat par classe » acceptable v2.0.0

## Definition of Done

- UX validée sur plan PCG seedé (033) et SYSCOHADA (034)

## Fichiers impactés

- `frontend/src/app/pages/pcg/pcg.ts`
- `backend/router_pcg.py` (extension optionnelle)
- `backend/schemas.py`
