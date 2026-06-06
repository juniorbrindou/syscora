# TICKET-060 — UI switch plan PCG / SYSCOHADA

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Plan comptable |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/031](../Epic 1/TICKET-031-modele-registre-plans-comptables.md)–[036](../Epic 1/TICKET-036-regles-metier-plan-aware.md) · Page PCG lecture seule existante |

## Contexte

`PUT /api/pcg/plan` permet de basculer entre PCG et SYSCOHADA (admin). La page `/pcg` affiche le plan actif en lecture seule sans action de switch.

## Objectif

Ajouter un contrôle admin (select ou segmented control) pour changer le plan comptable actif avec confirmation modale (action destructive / impact métier).

## Critères d'acceptation

- [ ] Affichage plan actuel (déjà présent) + contrôle switch visible admin uniquement
- [ ] Modale confirmation : avertissement impact saisies / comptes
- [ ] Appel `PUT /api/pcg/plan` avec `{ plan: "PCG" | "SYSCOHADA" }`
- [ ] Rechargement arborescence après switch
- [ ] Erreurs API affichées (plan invalide, droits insuffisants)
- [ ] Audit tracé (TICKET-053) ou TODO lié

## Definition of Done

- Switch manuel PCG → SYSCOHADA → PCG sans erreur console

## Fichiers impactés

- `frontend/src/app/pages/pcg/pcg.ts`
- `frontend/src/app/services/api.service.ts` (méthode `setPlanComptable`)
