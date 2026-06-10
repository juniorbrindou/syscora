# TICKET-130 — api.service Angular : rapports analytiques + interfaces TS

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 7 — Frontend rapports |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Frontend / Service |
| **Effort estimé** | S |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 122, 123, 124, 125 |

## Contexte

Les endpoints de rapports analytiques (P&L, balance, budget/réel, exports) sont disponibles côté backend. Ce ticket câble tous ces appels dans `api.service.ts` et définit les interfaces TypeScript avant la création des pages UI (tickets 131, 132).

## Objectif

Étendre `api.service.ts` et `models/index.ts` pour tous les rapports analytiques et exports.

## Critères d'acceptation

- [x] `frontend/src/app/models/index.ts` — ajout des interfaces (alignées sur les schémas backend réels : `BalanceAnalytiqueLigne` pour éviter la collision avec `BalanceLigne` GL existante) :
  ```typescript
  export interface PnlLigne {
    axe_code: string;
    axe_nom: string;
    section_code: string | null;
    section_nom: string | null;
    compte_code: string;
    compte_nom: string;
    compte_type: 'CHARGE' | 'PRODUIT' | 'NEUTRE';
    total_debit: number;
    total_credit: number;
    charges: number;
    produits: number;
    solde: number;
  }

  export interface PnlTotaux {
    total_charges: number;
    total_produits: number;
    resultat_net: number;
    nb_ecritures: number;
  }

  export interface PnlAnalytiqueResponse {
    date_debut: string;
    date_fin: string;
    lignes: PnlLigne[];
    totaux: PnlTotaux;
  }

  export interface BalanceLigne {
    compte_id: number;
    compte_code: string;
    compte_nom: string;
    compte_type: 'CHARGE' | 'PRODUIT' | 'NEUTRE';
    axe_code: string | null;
    section_code: string | null;
    solde_debit_cumul: number;
    solde_credit_cumul: number;
    solde_net: number;
    nb_ecritures: number;
  }

  export interface BalanceAnalytiqueResponse {
    lignes: BalanceLigne[];
    totaux: { total_debit: number; total_credit: number; equilibre: boolean };
  }

  export interface BudgetReelPeriode {
    label: string;
    date_debut: string;
    date_fin: string;
    prevu: number | null;
    realise: number;
    ecart: number | null;
    taux_realisation: number | null;
  }

  export interface BudgetReelResponse {
    annee: number;
    budget_nom: string | null;
    periodes: BudgetReelPeriode[];
    cumul: { prevu: number | null; realise: number; ecart: number | null; taux_realisation: number | null };
  }

  export type ExportFormat = 'xlsx' | 'csv';
  ```

- [x] `api.service.ts` — ajout des méthodes :
  ```typescript
  // Rapports analytiques
  getPnlAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; section_id?: number; groupe_par?: string }): Observable<ApiResponse<PnlAnalytiqueResponse>>
  getBalanceAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; compte_type?: string; avec_solde_nul?: boolean }): Observable<ApiResponse<BalanceAnalytiqueResponse>>
  getBudgetReelMultiPeriodes(params: { annee: number; budget_id?: number; axe_id?: number; granularite?: string }): Observable<ApiResponse<BudgetReelResponse>>
  getEvolutionNvsN1(params: { annee: number; axe_id?: number; granularite?: string }): Observable<ApiResponse<any>>

  // Exports (retournent un Blob)
  exportPnlAnalytique(params: { date_debut: string; date_fin: string; format: ExportFormat }): Observable<Blob>
  exportBalanceAnalytique(params: { date_debut: string; date_fin: string; format: ExportFormat }): Observable<Blob>
  exportBudgetReel(params: { annee: number; format: ExportFormat }): Observable<Blob>
  exportEcritures(params: { date_debut?: string; date_fin?: string; format: ExportFormat }): Observable<Blob>
  exportFactures(params: { date_debut?: string; date_fin?: string; format: ExportFormat }): Observable<Blob>
  ```

- [x] Les méthodes d'export utilisent `{ responseType: 'blob' }` dans le `HttpClient`
- [x] `npm test` passe

## Definition of Done

- Service et interfaces TS prêts pour les composants UI
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
