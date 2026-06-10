# TICKET-132 — UI comparaison budget vs réel multi-périodes

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 7 — Frontend rapports |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Frontend / UI |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 130, 131 |

## Contexte

La page de budget existante affiche une comparaison budget/réel sur une période unique. Ce ticket ajoute une vue multi-périodes accessible depuis la section Rapports, avec un graphique d'évolution mensuelle et la comparaison N vs N-1.

## Objectif

Ajouter un onglet "Budget vs Réel" dans `/rapports-analytiques` ou créer une page dédiée `/suivi-budgetaire`.

## Critères d'acceptation

- [x] Accessible depuis la sidebar (section Rapports) ou depuis un onglet de `/rapports-analytiques` — implémenté en 3e onglet « Budget vs Réel » de `/rapports-analytiques`

### Filtres
- Sélecteur d'année (liste des exercices existants)
- Sélecteur de budget (si plusieurs budgets sur l'exercice)
- Sélecteur d'axe (optionnel)
- Granularité : Mensuel / Trimestriel (radio)
- Bouton "Actualiser"

### Tableau multi-périodes
- Colonnes : Période | Prévu (€) | Réalisé (€) | Écart (€) | Taux réalisation (%)
- Coloration de l'écart : positif = vert (sur-réalisation), négatif = rouge (sous-réalisation)
- Taux réalisation : barre de progression visuelle (0–100%, au-delà = surcharge)
- Ligne de cumul en bas (total année)
- Si pas de budget : afficher uniquement les réalisés, colonne Prévu = "—"

### Graphique d'évolution (ECharts — déjà utilisé sur le dashboard)
- Graphique en barres groupées : Prévu (bleu) vs Réalisé (vert/rouge selon écart)
- Axe X : mois ou trimestres
- Axe Y : montant en €
- Tooltip au survol avec détail

### Vue N vs N-1
- Toggle "Comparer avec N-1"
- Ajoute une colonne "Réalisé N-1 (€)" et "Variation (%)" au tableau
- Variation positive (croissance) = vert, négative = rouge

### Export
- Bouton "Exporter" → Excel uniquement (format trop large pour CSV lisible)

- [x] Responsive (lecture tableau possible sur tablette 768px minimum)
- [x] Si aucun exercice créé : message d'invitation à créer un exercice + lien vers `/exercices`

## Definition of Done

- Rapport multi-périodes fonctionnel, graphique affiché
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/pages/rapports-analytiques/rapports-analytiques.ts` (ajout onglet ou section)
- Ou `frontend/src/app/pages/suivi-budgetaire/suivi-budgetaire.ts` (nouveau si page dédiée)
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/shell.ts`
