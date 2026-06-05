# TICKET-017 — UI rapprochement bancaire

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Trésorerie |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-016 ; backend [DAM/006](./DAM/TICKET-006-rapprochement-bancaire-auto.md) |

## Objectif

Interface rapprochement : suggestions, exécution auto (`dry_run`), rapprochement manuel ligne GL ↔ transaction.

## Critères d'acceptation

- [ ] Écran « Rapprochement » par compte bancaire
- [ ] Appels `POST …/rapprochement/suggestions` et `…/auto`
- [ ] Preview dry_run avant exécution réelle
- [ ] Rapprochement manuel avec validation montant / `force`
- [ ] Indicateur visuel transactions rapprochées vs en attente

## Fichiers impactés

- `frontend/src/app/pages/tresorerie/rapprochement/` ou sous-composants
- `api.service.ts`
