# TICKET-118 — Roadmap & priorités Epic 5

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 1 — Architecture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Documentation |
| **Effort estimé** | S |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 117 |

## Contexte

Suite au ticket 117 (architecture), ce ticket fixe l'ordre d'exécution des 22 tickets, les dépendances entre phases, et les décisions produit qui ne doivent pas être posées à l'utilisateur.

## Objectif

Valider le séquençage Epic 5 dans `PHASES.md` et compléter `AGENT.md` avec les décisions produit.

## Critères d'acceptation

- [ ] `tickets/PHASES.md` contient la section Epic 5 avec :
  - Tableau des 4 phases + tickets associés
  - Diagramme Mermaid des dépendances (119→120→121, etc.)
  - Tableau dépendances Epic 4 → Epic 5
- [ ] `tickets/AGENT.md` contient la section **Décisions produit Epic 5** avec au minimum :
  - Librairie export Excel : `openpyxl` (pur Python, pas de LibreOffice)
  - Journal clôture : code `CLOTURE` créé automatiquement s'il n'existe pas
  - Report à nouveau : journal `AN` (À-Nouveaux)
  - Compte résultat bénéficiaire : `120000` (Résultat de l'exercice — bénéfice)
  - Compte résultat déficitaire : `129000` (Résultat de l'exercice — perte)
  - Numérotation avoirs : `AV-YYYYMMDD-NNNNN` (même format que références écritures)
  - Niveaux relance : 1 = courtois, 2 = ferme, 3 = mise en demeure
  - Clôture irréversible : pas d'annulation après statut CLOS (seulement annuler EN_COURS_CLOTURE)
  - Export CSV : encoding UTF-8 avec BOM (compatibilité Excel)
  - Simulation clôture : calcule résultat_net sans aucune écriture persistée

## Definition of Done

- `PHASES.md` et `AGENT.md` mis à jour
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `tickets/PHASES.md`
- `tickets/AGENT.md`
