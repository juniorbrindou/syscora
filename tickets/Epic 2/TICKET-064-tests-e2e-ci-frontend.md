# TICKET-064 — Tests E2E frontend + CI npm test

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Qualité / CI |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | Epic 2 UI principales (044–063) · [Epic 1/013](../Epic 1/TICKET-013-auth-frontend-e2e.md) |

## Contexte

La CI GitHub Actions (`.github/workflows/ci.yml`) exécute pytest backend et build frontend, mais pas `npm test`. Le ticket 013 a posé les bases auth E2E ; la couverture frontend automatisée reste limitée.

## Objectif

Mettre en place une suite de tests E2E frontend (Playwright ou Karma/Jest selon stack Angular) et l'intégrer à GitHub Actions via `npm test`.

## Critères d'acceptation

- [ ] Framework E2E choisi et documenté dans README
- [ ] Scénarios minimum : login admin, navigation menu, page factures
- [ ] Script `npm test` exécutable en CI headless
- [ ] Job CI frontend étendu ou job dédié `e2e`
- [ ] Variables/secrets CI documentés (URL API mock ou service container)
- [ ] Tests stables (pas de flake > 5 %)

## Definition of Done

- PR verte sur branche feature avec job E2E

## Fichiers impactés

- `frontend/` (config test, specs)
- `.github/workflows/ci.yml`
- `README.md`
