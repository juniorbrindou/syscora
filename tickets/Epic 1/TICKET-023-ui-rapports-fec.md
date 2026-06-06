# TICKET-023 — Rapports comptables et export FEC (UI)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Rapports |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend `router_rapports.py` |

## Objectif

Page rapports : balance, résultat, bilan, export FEC (téléchargement fichier).

## Critères d'acceptation

- [ ] Sélecteur exercice / période
- [ ] Affichage tableaux balance, compte de résultat, bilan
- [ ] Bouton export FEC → download `.txt` conforme DGFiP
- [ ] États loading / vide

## Fichiers impactés

- `frontend/src/app/pages/rapports/*`
- `api.service.ts`
