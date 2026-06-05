# TICKET-026 — CI/CD GitHub Actions

| Champ | Valeur |
|---|---|
| **Phase** | 4 — Qualité |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | DevOps |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-025 |

## Contexte

Pipeline CI supprimé (commit « remove ci »). Pas de gate automatique sur PR.

## Objectif

Workflow GitHub Actions : lint/test backend + build frontend sur push/PR.

## Critères d'acceptation

- [ ] Job `backend` : install deps, pytest
- [ ] Job `frontend` : npm ci, npm test ou ng build
- [ ] Badge ou statut visible sur PR
- [ ] Pas de secrets requis pour CI de base

## Fichiers impactés

- `.github/workflows/ci.yml` (nouveau)
