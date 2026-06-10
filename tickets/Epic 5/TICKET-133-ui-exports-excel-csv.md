# TICKET-133 — UI exports Excel/CSV sur rapports et données

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Module** | Frontend / UI |
| **Phase** | 8 — Frontend exports |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 125, 130 |

## Contexte

Le service d'export backend (ticket 125) est prêt. Ce ticket ajoute les boutons d'export sur toutes les pages concernées (rapports analytiques, écritures, factures) en réutilisant un composant partagé.

## Objectif

Créer un composant Angular `ExportButtonComponent` réutilisable et l'intégrer sur toutes les pages concernées.

## Critères d'acceptation

- [x] Composant `frontend/src/app/shared/export-button/export-button.ts` (standalone) :
  - Inputs : `label: string` (ex. "Exporter"), `formats: ExportFormat[]` (ex. `['xlsx', 'csv']`), `exportFn: (format: ExportFormat) => Observable<Blob>`, `filename: string`
  - Affiche un bouton avec icône téléchargement
  - Si `formats.length > 1` : dropdown avec les options ("Excel .xlsx" / "CSV .csv")
  - Si `formats.length === 1` : bouton direct
  - Pendant le téléchargement : spinner, bouton désactivé
  - Sur succès : déclenche le téléchargement via `URL.createObjectURL(blob)` + `a.click()`
  - Sur erreur : toast "Erreur lors de l'export"

- [x] Intégration du composant sur les pages suivantes :

| Page | Endpoint export | Formats |
|---|---|---|
| `/rapports-analytiques` — onglet P&L | `exportPnlAnalytique()` | xlsx, csv |
| `/rapports-analytiques` — onglet Balance | `exportBalanceAnalytique()` | xlsx, csv |
| `/rapports-analytiques` — onglet Budget/Réel | `exportBudgetReel()` | xlsx |
| `/ecritures` | `exportEcritures()` | xlsx, csv |
| `/factures` | `exportFactures()` | xlsx, csv |

- [x] L'export respecte les filtres actifs sur la page (dates, axe, etc.) au moment du clic
- [x] Nom de fichier : `syscora-{rapport}-{YYYY-MM-DD}.{ext}` (date du jour)
- [x] `npm test` passe

## Definition of Done

- Export fonctionnel sur toutes les pages listées, fichier ouvert correctement dans Excel
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/shared/export-button/export-button.ts` (nouveau)
- `frontend/src/app/shared/export-button/export-button.html` (nouveau)
- `frontend/src/app/pages/rapports-analytiques/rapports-analytiques.ts`
- `frontend/src/app/pages/ecritures/ecritures.ts`
- `frontend/src/app/pages/factures/factures.ts`
