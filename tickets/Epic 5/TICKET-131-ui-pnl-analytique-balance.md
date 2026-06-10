# TICKET-131 — UI page P&L analytique + balance segmentée

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 7 — Frontend rapports |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Frontend / UI |
| **Effort estimé** | L |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 130 |

## Contexte

Les rapports analytiques (P&L et balance) permettent aux managers et comptables d'analyser la performance par centre de coûts, projet ou département. La page doit être interactive : filtres dynamiques, tableaux clairs avec totaux, et bouton d'export.

## Objectif

Créer la page `/rapports-analytiques` avec deux onglets : P&L par axe/section et Balance analytique segmentée.

## Critères d'acceptation

### Route et navigation
- [x] Route lazy-loadée : `{ path: 'rapports-analytiques', ... }` dans `app.routes.ts`
- [x] Lien dans la sidebar (section Rapports, visible comptable + manager + admin)
- [x] Deux onglets : "Compte de résultat" et "Balance analytique"

> Note : le filtre « section » n'est pas exposé par les endpoints backend (122/123) — filtres implémentés : période, axe, regroupement (P&L) ; période, axe, type compte, soldes zéro (balance).

### Onglet "Compte de résultat" (P&L analytique)

**Filtres (barre horizontale)**
- Sélecteur de période : `date_debut` + `date_fin` (pré-rempli mois en cours)
- Sélecteur axe (dropdown, optionnel)
- Sélecteur section (dropdown, filtré selon l'axe choisi, optionnel)
- Regrouper par : Axe / Section / Compte (radio buttons)
- Bouton "Actualiser" + indicateur de chargement

**Tableau P&L**
- Colonnes : Axe, Section, Compte, Type, Charges (€), Produits (€), Solde (€)
- Regroupement visuel par axe (ligne de sous-total par axe en gras)
- Types colorés : CHARGE (rouge clair), PRODUIT (vert clair)
- Ligne de total général en bas (fond coloré)
- Résultat net mis en évidence (positif = vert, négatif = rouge)
- Tableau vide : message "Aucune écriture analytique sur cette période"

**Récapitulatif**
- 3 cards en haut : Total Charges | Total Produits | Résultat Net

**Export**
- Bouton "Exporter" → dropdown : Excel (.xlsx) / CSV
- Téléchargement automatique via `URL.createObjectURL(blob)`

### Onglet "Balance analytique"

**Filtres**
- Période, Axe, Section, Type de compte (Tous / Charges / Produits / Neutres)
- Case "Inclure les comptes à solde zéro"

**Tableau balance**
- Colonnes : Compte, Type, Axe, Section, Débit cumulé (€), Crédit cumulé (€), Solde net (€), Nb écritures
- Indicateur équilibre : icône verte "Équilibré" ou rouge "Déséquilibre détecté"
- Ligne de totaux débit/crédit en bas
- Export Excel/CSV

- [x] Page responsive (min 768px pour les tableaux larges)
- [x] État de chargement (skeleton ou spinner) pendant les appels API
- [x] Les nombres monétaires utilisent le format `Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })`

## Definition of Done

- Page fonctionnelle, rapport cohérent avec les données saisies
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/pages/rapports-analytiques/rapports-analytiques.ts` (nouveau)
- `frontend/src/app/pages/rapports-analytiques/rapports-analytiques.html` (nouveau)
- `frontend/src/app/pages/rapports-analytiques/rapports-analytiques.css` (nouveau)
- `frontend/src/app/layout/shell.ts`
- `frontend/src/app/app.routes.ts`
