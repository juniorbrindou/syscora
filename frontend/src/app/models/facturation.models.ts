import { TauxTVA } from './compta.models';

export type TypeTiers = 'CLIENT' | 'FOURNISSEUR' | 'LES_DEUX';

export interface Tiers {
  id: number; code: string; raison_sociale: string; type: TypeTiers;
  email?: string; telephone?: string; adresse?: string; siret?: string;
  tva_intracom?: string; code_pays?: string;
  compte_client_id?: number; compte_fournisseur_id?: number;
  is_active: boolean; created_at: string;
}

export interface TiersCreateRequest { code: string; raison_sociale: string; type: TypeTiers; email?: string; telephone?: string; adresse?: string; siret?: string; tva_intracom?: string; code_pays?: string; }

export interface LigneFacture {
  id: number; designation: string; quantite: number; prix_unitaire_ht: number;
  montant_ht: number; montant_tva: number; montant_ttc: number; taux_tva_id: number;
  taux_tva?: TauxTVA;
}

export interface Facture {
  id: number; numero: string; type: string; statut: string; tiers_id: number;
  date_facture: string; date_echeance?: string; reference_externe?: string; notes?: string;
  total_ht: number; total_tva: number; total_ttc: number; user_id: number; created_at: string;
  facture_recurrente_id?: number;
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

// ── Epic 7 — Catalogue articles ───────────────────────────────────────────────

export type TypeArticle = 'PRODUIT' | 'SERVICE';

export interface Article {
  id: number; code: string; designation: string; description?: string;
  type: TypeArticle; prix_unitaire_ht: number; taux_tva_id: number;
  compte_produit_id?: number; is_active: boolean; created_at: string; updated_at: string;
}

export interface ArticleCreateRequest {
  code: string; designation: string; description?: string; type: TypeArticle;
  prix_unitaire_ht: number; taux_tva_id: number; compte_produit_id?: number;
}

// ── Epic 7 — Devis ────────────────────────────────────────────────────────────

export type DevisStatut = 'BROUILLON' | 'ENVOYE' | 'ACCEPTE' | 'REFUSE' | 'EXPIRE' | 'CONVERTI';

export interface LigneDevis {
  id: number; article_id?: number; designation: string; quantite: number;
  prix_unitaire_ht: number; montant_ht: number; montant_tva: number;
  montant_ttc: number; taux_tva_id: number;
}

export interface LigneDevisCreate {
  designation: string; quantite: number; prix_unitaire_ht: number;
  taux_tva_id: number; article_id?: number;
}

export interface Devis {
  id: number; numero: string; statut: DevisStatut; tiers_id: number;
  date_devis: string; date_validite: string; notes?: string;
  total_ht: number; total_tva: number; total_ttc: number;
  facture_id?: number; user_id: number; created_at: string;
  tiers?: Tiers; lignes: LigneDevis[];
}

export interface DevisCreateRequest {
  tiers_id: number; date_devis: string; date_validite: string;
  notes?: string; lignes: LigneDevisCreate[];
}

// ── Epic 7 — Factures récurrentes ─────────────────────────────────────────────

export type PeriodiciteRecurrence = 'MENSUELLE' | 'TRIMESTRIELLE' | 'SEMESTRIELLE' | 'ANNUELLE';

export interface LigneRecurrente {
  id: number; article_id?: number; designation: string;
  quantite: number; prix_unitaire_ht: number; taux_tva_id: number;
}

export interface LigneRecurrenteCreate {
  designation: string; quantite: number; prix_unitaire_ht: number;
  taux_tva_id: number; article_id?: number;
}

export interface FactureGenereeInfo {
  id: number; numero: string; statut: string; date_facture: string; total_ttc: number;
}

export interface FactureRecurrente {
  id: number; libelle: string; tiers_id: number; periodicite: PeriodiciteRecurrence;
  jour_emission: number; date_debut: string; date_fin?: string;
  prochaine_emission: string; echeance_jours: number; notes?: string;
  is_active: boolean; nb_factures_generees: number; user_id: number; created_at: string;
  tiers?: Tiers; lignes: LigneRecurrente[]; factures_generees?: FactureGenereeInfo[];
}

export interface FactureRecurrenteCreateRequest {
  libelle: string; tiers_id: number; periodicite: PeriodiciteRecurrence;
  jour_emission: number; date_debut: string; date_fin?: string;
  echeance_jours: number; notes?: string; lignes: LigneRecurrenteCreate[];
}

// ── Epic 7 — Pièces jointes ───────────────────────────────────────────────────

export type EntitePieceJointe = 'FACTURE' | 'ECRITURE_GL' | 'DEVIS' | 'AVOIR';

export interface PieceJointe {
  id: number; entite_type: EntitePieceJointe; entite_id: number;
  nom_fichier: string; mime_type: string; taille_octets: number;
  user_id: number; created_at: string;
}

// ── Epic 7 — Factur-X ─────────────────────────────────────────────────────────

export interface FacturXVerification {
  conforme: boolean;
  champs_manquants: string[];
}
