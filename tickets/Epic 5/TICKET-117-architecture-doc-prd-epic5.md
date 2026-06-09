# TICKET-117 — Architecture doc + PRD Epic 5

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 1 — Architecture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Documentation |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | — |

## Contexte

Epic 5 introduit quatre axes fonctionnels nouveaux : clôture d'exercice, rapports analytiques avancés, exports Excel/CSV, avoirs et relances. Avant de coder, il faut formaliser l'architecture des nouveaux modèles, endpoints et flux.

## Objectif

Créer le document d'architecture de référence pour Epic 5 et initialiser la structure de pilotage (dossier `tickets/Epic 5/`, README, STATUS).

## Critères d'acceptation

- [x] `tickets/Epic 5/ARCHITECTURE-REPORTING-CLOTURE.md` créé avec :
  - Schéma entités `ExerciceComptable`, `Avoir`, `LigneAvoir`, `RelanceClient`
  - Enums complets (`ExerciceStatut`, `AvoirStatut`, `RelanceCanal`, `RelanceStatut`)
  - Flux de clôture étape par étape
  - Logique SQL des rapports analytiques (P&L, balance, budget vs réel)
  - Liste complète des nouveaux endpoints API
  - Tableau des permissions
  - Dépendances Epic 4 → Epic 5
- [x] `tickets/Epic 5/README.md` créé avec index des 22 tickets (117–138)
- [x] `tickets/STATUS.md` mis à jour : Epic 5 mentionné
- [x] `tickets/PHASES.md` mis à jour : Epic 5 ajouté
- [x] `tickets/AGENT.md` mis à jour : décisions produit Epic 5

## Definition of Done

- Architecture validée par l'utilisateur
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `tickets/Epic 5/ARCHITECTURE-REPORTING-CLOTURE.md` (nouveau)
- `tickets/Epic 5/README.md` (nouveau)
- `tickets/STATUS.md`
- `tickets/PHASES.md`
- `tickets/AGENT.md`
