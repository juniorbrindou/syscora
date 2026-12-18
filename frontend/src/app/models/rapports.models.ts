export interface BalanceLigne { compte_numero: string; compte_libelle: string; classe: number; debit_total: number; credit_total: number; solde_debiteur: number; solde_crediteur: number; }
export interface Balance { exercice: number; date_debut: string; date_fin: string; lignes: BalanceLigne[]; total_debit: number; total_credit: number; }

export interface ResultatLigne { compte_numero: string; compte_libelle: string; montant: number; }
export interface Resultat { exercice: number; charges: ResultatLigne[]; produits: ResultatLigne[]; total_charges: number; total_produits: number; resultat_net: number; }
export interface BilanSection { libelle: string; lignes: ResultatLigne[]; total: number; }
export interface Bilan { exercice: number; actif: BilanSection[]; passif: BilanSection[]; total_actif: number; total_passif: number; }

export interface KPIs {
  total_charges: number; total_produits: number; resultat: number; nb_ecritures: number; nb_axes_actifs: number;
  trend_charges?: number | null; trend_produits?: number | null; trend_resultat?: number | null; trend_ecritures?: number | null;
}
export interface RepartitionItem { axe: string; type: string; montant: number; }
export interface RepartitionChargeItem { compte: string; libelle: string; montant: number; }
export interface DerniereEcritureItem { id: number; reference: string; date_ecriture: string; libelle: string; journal: string; montant: number; }
export interface EvolutionItem { mois: string; charges: number; produits: number; }

export interface PnlLigne {
  axe_id: number | null;
  axe_code: string | null;
  axe_nom: string | null;
  compte_id: number;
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
}

export interface PnlAnalytiqueResponse {
  date_debut: string;
  date_fin: string;
  lignes: PnlLigne[];
  totaux: PnlTotaux;
  nb_ecritures: number;
}

export interface BalanceAnalytiqueLigne {
  compte_id: number;
  compte_code: string;
  compte_nom: string;
  compte_type: 'CHARGE' | 'PRODUIT' | 'NEUTRE';
  axe_id: number | null;
  axe_code: string | null;
  solde_debit_cumul: number;
  solde_credit_cumul: number;
  solde_net: number;
  nb_ecritures: number;
}

export interface BalanceAnalytiqueResponse {
  lignes: BalanceAnalytiqueLigne[];
  totaux: { total_debit: number; total_credit: number; equilibre: boolean };
}

export interface BudgetReelCompte {
  compte_code: string;
  compte_nom: string;
  prevu: number | null;
  realise: number;
  ecart: number | null;
}

export interface BudgetReelPeriode {
  label: string;
  date_debut: string;
  date_fin: string;
  prevu: number | null;
  realise: number;
  ecart: number | null;
  taux_realisation: number | null;
  comptes: BudgetReelCompte[];
}

export interface BudgetReelResponse {
  annee: number;
  budget_nom: string | null;
  periodes: BudgetReelPeriode[];
  cumul: { prevu: number | null; realise: number; ecart: number | null; taux_realisation: number | null };
}

export interface EvolutionNn1Periode {
  label: string;
  date_debut: string;
  date_fin: string;
  realise_n: number;
  realise_n1: number;
  ecart: number;
  variation_pct: number | null;
}

export interface EvolutionNn1Response {
  annee: number;
  periodes: EvolutionNn1Periode[];
}
