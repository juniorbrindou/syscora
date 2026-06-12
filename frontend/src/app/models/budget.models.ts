import { CompteGeneral, AxeAnalytique } from './compta.models';

export interface LigneBudget { id: number; compte_id: number; axe_id?: number; montant_prevu: number; notes?: string; compte?: CompteGeneral; axe?: AxeAnalytique; }
export interface Budget { id: number; libelle: string; exercice: number; type: string; is_locked: boolean; user_id: number; created_at: string; lignes: LigneBudget[]; }
export interface BudgetVsReelItem { compte_id: number; compte_numero: string; compte_libelle: string; montant_prevu: number; montant_realise: number; ecart: number; taux_realisation?: number; }
export interface BudgetComparaisonMeta {
  approximation_analytique: boolean;
  exercice_debut: string;
  exercice_fin: string;
}
export interface BudgetVsReel { budget_id: number; exercice: number; lignes: BudgetVsReelItem[]; total_prevu: number; total_realise: number; ecart_total: number; meta?: BudgetComparaisonMeta; }
export interface LigneRevisionBudget {
  id: number;
  revision_id: number;
  ligne_budget_id?: number;
  compte_id: number;
  axe_id?: number;
  montant_avant: number;
  montant_apres: number;
  action: 'MODIFICATION' | 'AJOUT' | 'SUPPRESSION';
}
export interface RevisionBudget {
  id: number;
  budget_id: number;
  numero: string;
  libelle: string;
  commentaire?: string;
  statut: 'BROUILLON' | 'VALIDEE' | 'ANNULEE';
  user_id: number;
  validated_at?: string;
  created_at: string;
  lignes: LigneRevisionBudget[];
}
export interface LigneRevisionBudgetCreate {
  ligne_budget_id?: number;
  compte_id: number;
  axe_id?: number;
  montant_apres: number;
  action: 'MODIFICATION' | 'AJOUT' | 'SUPPRESSION';
}
export interface RevisionBudgetCreateRequest {
  libelle: string;
  commentaire?: string;
  lignes: LigneRevisionBudgetCreate[];
}

export interface LigneBudgetCreate { compte_id: number; axe_id?: number; montant_prevu: number; notes?: string; }
export interface BudgetCreateRequest { libelle: string; exercice: number; type: string; lignes: LigneBudgetCreate[]; }
