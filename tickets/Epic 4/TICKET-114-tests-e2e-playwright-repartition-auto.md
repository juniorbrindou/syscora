# TICKET-114 — Tests E2E Playwright répartition automatique

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 4 — Qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / E2E |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-112, TICKET-108 |

## Contexte

Le parcours complet doit être validé en CI (pattern Epic 3 ticket 088 / Epic 2 ticket 064).

## Objectif

Spec Playwright `frontend/e2e/repartition-auto.spec.ts` :

1. Login tenant demo
2. Naviguer règles répartition → créer règle FIXE 70/30
3. Simuler → vérifier preview ≥ 1 ligne
4. Exécuter → vérifier toast + historique
5. Ouvrir écriture source → répartition 70/30 visible

## Critères d'acceptation

- [ ] Spec stable (pas de sleep arbitraire > 500 ms)
- [ ] Job CI Playwright inclut le spec
- [ ] Données seed demo suffisantes (TICKET-108)
- [ ] Screenshots on failure activés

## Definition of Done

- `npm run e2e` vert localement avec stack SQLite/API test

## Fichiers impactés

- `frontend/e2e/repartition-auto.spec.ts` (nouveau)
- `.github/workflows/ci.yml`
- `frontend/playwright.config.ts` (si tag @epic4)
