import { TauxTVA } from './compta.models';

export type TypeTiers = 'CLIENT' | 'FOURNISSEUR' | 'LES_DEUX';

export interface Tiers {
  id: number; code: string; raison_sociale: string; type: TypeTiers;
  email?: string; telephone?: string; adresse?: string; siret?: string;
  compte_client_id?: number; compte_fournisseur_id?: number;
  is_active: boolean; created_at: string;
}

export interface TiersCreateRequest { code: string; raison_sociale: string; type: TypeTiers; email?: string; telephone?: string; adresse?: string; siret?: string; }

export interface LigneFacture {
  id: number; designation: string; quantite: number; prix_unitaire_ht: number;
  montant_ht: number; montant_tva: number; montant_ttc: number; taux_tva_id: number;
  taux_tva?: TauxTVA;
}

export interface Facture {
  id: number; numero: string; type: string; statut: string; tiers_id: number;
  date_facture: string; date_echeance?: string; reference_externe?: string; notes?: string;
  total_ht: number; total_tva: number; total_ttc: number; user_id: number; created_at: string;
  tiers?: Tiers; lignes: LigneFacture[];
}

export interface LigneFactureCreate { designation: string; quantite: number; prix_unitaire_ht: number; taux_tva_id: number; }
export interface FactureCreateRequest { tiers_id: number; type: string; date_facture: string; date_echeance?: string; lignes: LigneFactureCreate[]; }

export type AvoirStatut = 'BROUILLON' | 'EMIS' | 'ANNULE';

export interface LigneAvoir {
  id: number;
  avoir_id: number;
  designation: string;
  quantite: number;
  prix_unitaire_ht: number;
  montant_ht: number;
  montant_tva: number;
  montant_ttc: number;
  taux_tva_id: number | null;
}

export interface LigneAvoirCreate {
  designation: string;
  quantite: number;
  prix_unitaire_ht: number;
  montant_ht: number;
  montant_tva: number;
  montant_ttc: number;
  taux_tva_id?: number | null;
}

export interface Avoir {
  id: number;
  numero_avoir: string;
  facture_origine_id: number;
  tiers_id: number;
  date_avoir: string;
  motif: string;
  montant_ht: number;
  montant_tva: number;
  montant_ttc: number;
  statut: AvoirStatut;
  ecriture_gl_id: number | null;
  created_by_id: number;
  created_at: string;
  updated_at: string;
  lignes: LigneAvoir[];
}

export interface AvoirCreate {
  facture_origine_id: number;
  date_avoir: string;
  motif: string;
  lignes: LigneAvoirCreate[];
}

export type RelanceCanal = 'EMAIL' | 'MANUEL';
export type RelanceStatut = 'ENVOYEE' | 'ECHEC' | 'IGNOREE';

export interface RelanceClient {
  id: number;
  tiers_id: number;
  facture_id: number;
  date_relance: string;
  niveau: number;
  canal: RelanceCanal;
  statut: RelanceStatut;
  email_destinataire: string | null;
  objet_email: string | null;
  corps_email: string | null;
  created_by_id: number;
  created_at: string;
}

export interface RelanceClientCreate {
  facture_id: number;
  niveau: number;
  canal?: RelanceCanal;
  email_destinataire?: string;
  objet_email?: string;
  corps_email?: string;
}

export interface FactureRetardInfo {
  facture_id: number;
  numero: string;
  tiers_id: number;
  tiers_nom: string;
  tiers_email: string | null;
  montant_ttc: number;
  date_echeance: string;
  jours_retard: number;
  nb_relances_anterieures: number;
}

export interface TemplateRelance {
  objet: string;
  corps: string;
}

export interface TemplatesRelanceResponse {
  templates: Record<string, TemplateRelance>;
  niveau_max: number;
  smtp_configured: boolean;
}
