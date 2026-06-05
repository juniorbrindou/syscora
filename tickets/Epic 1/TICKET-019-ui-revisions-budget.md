# TICKET-019 — UI révisions budget et création budget

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Budget |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend [DAM/004](./DAM/TICKET-004-revision-budget.md), [DAM/007](./DAM/TICKET-007-budget-vs-realise-correction.md) |

## Objectif

Compléter la page budgets : création budget + lignes, révisions (brouillon → valider), comparaison avec meta `approximation_analytique`.

## Critères d'acceptation

- [ ] Formulaire création budget (exercice, lignes compte/montant)
- [ ] Liste révisions par budget, création révision sur budget verrouillé
- [ ] Valider / annuler révision
- [ ] Graphique ou tableau comparaison budget vs réalisé (données API corrigées)
- [ ] Badge si `approximation_analytique: true`

## Fichiers impactés

- `frontend/src/app/pages/budgets/*`
- `api.service.ts`, modèles TypeScript
