# TICKET-165 — api.service Angular + interfaces TypeScript Epic 7

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Frontend |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Services |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 158, 159, 160, 161, 162, 163, 164 |

## Contexte

`services/api.service.ts` est la source unique des appels HTTP et `models/index.ts` centralise les interfaces synchronisées avec les réponses API. Les 5 blocs backend de l'Epic 7 doivent y être exposés avant toute UI.

## Objectif

Ajouter les interfaces TypeScript et les méthodes API pour : articles, devis, factures récurrentes, pièces jointes, Factur-X.

## Interfaces (`models/index.ts`)

- `Article`, `ArticleCreate` — avec `type: 'PRODUIT' | 'SERVICE'`
- `Devis`, `LigneDevis`, `DevisCreate` — avec `statut: 'BROUILLON' | 'ENVOYE' | 'ACCEPTE' | 'REFUSE' | 'EXPIRE' | 'CONVERTI'`
- `FactureRecurrente`, `LigneFactureRecurrente` — avec `periodicite` union type
- `PieceJointe` — avec `entite_type` union type
- `FacturXVerification` — `{ conforme: boolean; champs_manquants: string[] }`
- `Tiers` : ajout `tva_intracom?: string`, `code_pays?: string`

## Méthodes API

| Bloc | Méthodes |
|---|---|
| Articles | `getArticles(params)`, `getArticle(id)`, `createArticle`, `updateArticle`, `deleteArticle` |
| Devis | `getDevisList(params)`, `getDevis(id)`, `createDevis`, `updateDevis`, `deleteDevis`, `envoyerDevis`, `accepterDevis`, `refuserDevis`, `convertirDevis`, `downloadDevisPdf` (Blob) |
| Récurrentes | `getFacturesRecurrentes(params)`, `getFactureRecurrente(id)`, `createFactureRecurrente`, `updateFactureRecurrente`, `toggleFactureRecurrente`, `deleteFactureRecurrente`, `genererFactureRecurrente` |
| Pièces jointes | `getPiecesJointes(entiteType, entiteId)`, `uploadPieceJointe(entiteType, entiteId, file)` (FormData), `downloadPieceJointe(id)` (Blob), `deletePieceJointe(id)` |
| Factur-X | `downloadFacturX(factureId)` (Blob), `verifierFacturX(factureId)` |

## Critères d'acceptation

- [ ] Toutes les méthodes typées `Observable<ApiResponse<T>>` / `Observable<PaginatedResponse<T>>`, fidèles aux schemas backend
- [ ] Téléchargements en `responseType: 'blob'` (pattern PDF facture existant)
- [ ] Upload en `FormData` sans header Content-Type manuel
- [ ] `npm run build` sans erreur de typage

## Definition of Done

- Compilation OK, aucune UI encore — uniquement la couche service

## Fichiers impactés

- `frontend/src/app/models/index.ts`
- `frontend/src/app/services/api.service.ts`
