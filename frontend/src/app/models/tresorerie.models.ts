import { CompteGeneral } from './compta.models';

export interface CompteBancaire {
  id: number;
  code: string;
  libelle: string;
  iban?: string;
  bic?: string;
  compte_gl_id: number;
  is_active: boolean;
  compte_gl?: CompteGeneral;
}

export interface Paiement {
  id: number;
  facture_id: number;
  montant: number;
  date_paiement: string;
  mode: 'VIREMENT' | 'CHEQUE' | 'ESPECES' | 'CARTE' | string;
  compte_bancaire_id?: number;
  ecriture_gl_id?: number;
  reference?: string;
  created_at: string;
}

export interface PaiementCreateRequest {
  montant: number;
  date_paiement: string;
  mode: 'VIREMENT' | 'CHEQUE' | 'ESPECES' | 'CARTE' | string;
  compte_bancaire_id: number;
  reference?: string;
}

export interface TransactionBancaire {
  id: number;
  compte_bancaire_id: number;
  date_operation: string;
  date_valeur?: string;
  libelle: string;
  montant: number;
  sens: 'DEBIT' | 'CREDIT';
  reference_banque?: string;
  is_reconciled: boolean;
  ecriture_gl_id?: number;
}

export interface ImportBancaireResult {
  imported: number;
  skipped: number;
  errors: string[];
}

export interface CompteBancaireCreateRequest {
  code: string;
  libelle: string;
  iban?: string;
  bic?: string;
  compte_gl_id: number;
}

export interface RapprochementSuggestion {
  transaction_id: number;
  ligne_ecriture_id: number;
  score: number;
  criteres: string[];
}

export interface RapprochementSuggestionsResponse {
  suggestions: RapprochementSuggestion[];
  unmatched_transactions: number;
  unmatched_lignes: number;
}

export interface RapprochementAutoDetail {
  transaction_id: number;
  ligne_ecriture_id: number;
  score: number;
  status: string;
}

export interface RapprochementAutoResponse {
  matched: number;
  skipped: number;
  details: RapprochementAutoDetail[];
}
