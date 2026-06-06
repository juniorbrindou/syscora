# TICKET-018 — UI périodes comptables

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Périodes comptables |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend [TICKET-003](./TICKET-003-blocage-periode-cloturee.md), [TICKET-010](./TICKET-010-reouverture-periode-comptable.md) |

## Objectif

Gérer les périodes : liste, création, clôture, réouverture (motif obligatoire).

## Critères d'acceptation

- [ ] Page `/periodes` avec statut ouvert/clôturé
- [ ] Actions clôturer / réouvrir avec confirmation + champ motif (min 10 car.)
- [ ] Permission `periodes.write` pour actions sensibles
- [ ] Messages succès (nb écritures verrouillées/déverrouillées)

## Fichiers impactés

- `frontend/src/app/pages/periodes/` (nouveau)
- `api.service.ts`, routes, menu
