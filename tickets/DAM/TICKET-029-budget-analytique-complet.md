# TICKET-029 — Budget vs réalisé — ventilation analytique complète

| Champ | Valeur |
|---|---|
| **Phase** | Backend polish |
| **Priorité** | P3 — Amélioration |
| **Statut** | ouvert |
| **Module** | Budget / Analytique |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-019 ; backend [DAM/007](./DAM/TICKET-007-budget-vs-realise-correction.md) |

## Contexte

Comparaison budget utilise fallback `approximation_analytique: true` si pas de ventilation sur l'axe.

## Objectif

Calcul réalisé par axe analytique quand `LigneBudget.axe_id` est renseigné, sans approximation si données présentes.

## Critères d'acceptation

- [ ] Requête joint `RepartitionAnalytique` / écritures analytiques correctement
- [ ] Tests avec ventilation 100 % sur axe
- [ ] `approximation_analytique: false` quand ventilation OK
- [ ] Documentation comportement fallback

## Fichiers impactés

- `backend/budget_service.py`
- `backend/tests/test_budget_comparaison.py`
