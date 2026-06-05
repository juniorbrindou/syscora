# TICKET-042 — Sync documentation gouvernance Epic 2

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | doc |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Documentation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | Epic 1 livré (tag v1.0.0) |

## Contexte

Après la livraison de l'Epic 1 (MVP v1.0.0, tickets 001–041), la documentation racine et tickets doit refléter la bascule vers l'Epic 2. Les fichiers `README.md`, `CLAUDE.md`, `PHASES.md` et `STATUS.md` contiennent encore des références à des phases « en cours » de l'Epic 1.

## Objectif

Synchroniser la documentation projet pour distinguer clairement Epic 1 (livré) et Epic 2 (backlog actif), avec liens cohérents entre tous les fichiers de pilotage.

## Critères d'acceptation

- [ ] `README.md` racine : état Epic 1 v1.0.0 livré + Epic 2 en cours
- [ ] `CLAUDE.md` : section état projet / roadmap alignée sur Epic 1 / Epic 2
- [ ] `tickets/PHASES.md` : Epic 1 archivé, Epic 2 actif avec axes
- [ ] `tickets/STATUS.md` : sections Epic 1 (référence) + Epic 2 backlog
- [ ] `tickets/README.md` : structure et légende Epic documentées
- [ ] Aucune mention « prochain ticket 011 » ou phase 3 « en cours » obsolète

## Definition of Done

- PR ou commit doc uniquement ; pas de changement fonctionnel
- Revue croisée des 5 fichiers pour cohérence des liens relatifs

## Fichiers impactés

- `README.md`
- `CLAUDE.md`
- `tickets/README.md`
- `tickets/PHASES.md`
- `tickets/STATUS.md`
