# TICKET-140 — Roadmap & priorités Epic 6

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Architecture |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Documentation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 139 |

## Contexte

Après la documentation de l'architecture (TICKET-139), il faut figer l'ordre d'exécution de l'Epic en tenant compte des dépendances entre correctifs (ex. : la suppression sessionStorage dépend des guards Angular).

## Objectif

Mettre à jour `tickets/PHASES.md` avec la section Epic 6, valider l'ordre des 17 tickets et identifier les quick-wins à traiter en premier (sécurité critique avant qualité).

## Critères d'acceptation

- [ ] Section Epic 6 ajoutée dans `tickets/PHASES.md`
- [ ] Ordre d'exécution validé : sécurité critique (141-144) → backend (145-147) → frontend (148-150) → infra (151-153) → release (154-155)
- [ ] Tickets de la phase sécurité critique marqués **P1**
- [ ] `tickets/Epic 6/README.md` mis à jour avec ordre d'exécution

## Definition of Done

- `PHASES.md` mis à jour
- Ordre finalisé et cohérent avec les dépendances hard

## Fichiers impactés

- `tickets/PHASES.md`
- `tickets/Epic 6/README.md`
