# TICKET-157 — Roadmap & priorités Epic 7

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Architecture |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Documentation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 156 |

## Contexte

L'Epic 7 contient 18 tickets répartis sur 8 phases. L'ordre d'exécution doit respecter les dépendances techniques (modèles avant API, API avant UI) et prioriser les blocs à contrainte réglementaire (Factur-X).

## Objectif

Valider l'ordre d'exécution, les priorités et le découpage des phases dans `tickets/STATUS.md` et `tickets/PHASES.md`.

## Ordre proposé

| Phase | Tickets | Bloc |
|---|---|---|
| 1 — Architecture | 156, 157 | PRD + roadmap |
| 2 — Backend articles | 158 | Catalogue |
| 3 — Backend devis | 159, 160 | Devis + conversion |
| 4 — Backend récurrentes | 161, 162 | Modèle + scheduler |
| 5 — Backend pièces jointes | 163 | GED légère |
| 6 — Backend Factur-X | 164 | E-invoicing |
| 7 — Frontend | 165, 166, 167, 168, 169, 170 | UI 5 blocs |
| 8 — Qualité & release | 171, 172, 173 | Tests + tag |

## Critères d'acceptation

- [ ] `tickets/STATUS.md` mis à jour avec la section Epic 7 et le compteur 0/18
- [ ] `tickets/PHASES.md` mis à jour avec les phases et la chaîne de migrations
- [ ] Priorités confirmées : P1 sur 158, 159, 160, 163, 164, 167 (chemin critique réglementaire + valeur métier)
- [ ] Dépendances inter-tickets validées (ex. 160 dépend de 159 ; 162 dépend de 161 ; 165 dépend de 158–164)

## Definition of Done

- Roadmap publiée, aucun ticket orphelin ni dépendance circulaire

## Fichiers impactés

- `tickets/STATUS.md`
- `tickets/PHASES.md`
