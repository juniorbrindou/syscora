export type TypeCompte = 'CHARGE' | 'PRODUIT' | 'NEUTRE';
export type TypeAxe = 'CENTRE_COUT' | 'PROJET' | 'DEPARTEMENT';
export type SensEcriture = 'DEBIT' | 'CREDIT';
export type TypeCompteGeneral = 'ACTIF' | 'PASSIF' | 'CHARGE' | 'PRODUIT' | 'BILAN';
export type TypeJournal = 'ACHATS' | 'VENTES' | 'BANQUE' | 'CAISSE' | 'OPERATIONS_DIVERSES';
export type PlanComptableCode = 'PCG' | 'SYSCOHADA';
export type ExerciceStatut = 'OUVERT' | 'EN_COURS_CLOTURE' | 'CLOS';
export type TypeCleRepartition = 'FIXE' | 'PROPORTIONNEL_SECTION';

export interface CompteAnalytique { id: number; code: string; libelle: string; type: TypeCompte; is_active: boolean; created_at: string; }
export interface AxeAnalytique { id: number; code: string; libelle: string; type: TypeAxe; is_active: boolean; created_at: string; }
export interface SectionAnalytique { id: number; code: string; libelle: string; axe_id: number; is_active: boolean; created_at: string; }

export interface EcritureAnalytique {
  id: number; reference: string; date_ecriture: string; libelle: string; montant: number;
  sens: SensEcriture; devise: string; compte_id: number; axe_id: number; user_id: number;
  created_at: string; compte?: CompteAnalytique; axe?: AxeAnalytique;
  repartition_auto_execution_id?: number | null;
}

export interface ClasseComptable { id: number; numero: number; libelle: string; }
export interface CompteGeneral {
  id: number; numero: string; libelle: string; type: TypeCompteGeneral;
  classe_id: number; is_active: boolean; created_at: string; classe?: ClasseComptable;
  chart_of_accounts?: PlanComptableCode;
  parent_id?: number | null;
  niveau?: number;
  is_collectif?: boolean;
  allow_manual_entry?: boolean;
}

export interface CompteGeneralCreateRequest {
  numero: string;
  libelle: string;
  type: TypeCompteGeneral;
  classe_id: number;
  parent_id?: number | null;
  niveau?: number;
  is_collectif?: boolean;
  allow_manual_entry?: boolean;
}

export interface CompteGeneralUpdateRequest {
  libelle?: string;
  type?: TypeCompteGeneral;
  is_active?: boolean;
  parent_id?: number | null;
  niveau?: number;
  is_collectif?: boolean;
  allow_manual_entry?: boolean;
}

export interface TauxTVACreateRequest { taux: number; libelle: string; }
export interface TauxTVA { id: number; taux: number; libelle: string; is_active: boolean; }

export interface Journal { id: number; code: string; libelle: string; type: TypeJournal; is_active: boolean; }

export interface LigneEcriture {
  id: number; compte_id: number; libelle?: string;
  debit: number; credit: number; compte?: CompteGeneral;
}

export interface EcritureGL {
  id: number; reference: string; date_ecriture: string; libelle: string;
  journal_id: number; user_id: number; is_locked: boolean; created_at: string;
  annulee_par?: string | null; est_annulation?: boolean; origine?: string | null;
  journal?: Journal; lignes: LigneEcriture[];
}

export interface CompteCreateRequest { code: string; libelle: string; type: TypeCompte; }
export interface AxeCreateRequest { code: string; libelle: string; type: TypeAxe; }
export interface EcritureCreateRequest { date_ecriture: string; libelle: string; montant: number; sens: SensEcriture; devise: string; compte_id: number; axe_id: number; }
export interface LigneGLCreate { compte_id: number; libelle?: string; debit: number; credit: number; }
export interface EcritureGLCreate { date_ecriture: string; libelle: string; journal_id: number; lignes: LigneGLCreate[]; }

export interface LigneNonLettree {
  id: number;
  ecriture_id: number;
  ecriture_reference: string;
  ecriture_date: string;
  libelle?: string;
  debit: number;
  credit: number;
  solde: number;
  lettre?: string | null;
}

export interface LettrageCreateRequest {
  compte_id: number;
  ligne_ids: number[];
}

export interface LettrageResponse {
  lettre: string;
  compte_id: number;
  nb_lignes: number;
  total_debit: number;
  total_credit: number;
}

export interface RepartitionLigne {
  id?: number;
  axe_id: number;
  section_id?: number | null;
  pourcentage: number;
  montant_reparti?: number;
  axe?: AxeAnalytique;
  section?: SectionAnalytique;
}

export interface RepartitionAnalytique {
  id: number;
  ecriture_id: number;
  lignes: RepartitionLigne[];
}

export interface RepartitionCreateRequest {
  ecriture_id: number;
  lignes: { axe_id: number; section_id?: number | null; pourcentage: number }[];
}

export interface SectionCreateRequest {
  code: string;
  libelle: string;
  axe_id: number;
}

export interface SectionUpdateRequest {
  code?: string;
  libelle?: string;
  axe_id?: number;
  is_active?: boolean;
}

export interface RegleRepartitionLigne {
  id?: number;
  axe_id: number;
  section_id?: number | null;
  pourcentage?: number | null;
  poids?: number | null;
  axe?: AxeAnalytique;
  section?: SectionAnalytique;
}

export interface RegleRepartition {
  id: number;
  libelle: string;
  type_cle: TypeCleRepartition;
  axe_cible_id?: number | null;
  compte_prefix?: string | null;
  is_active: boolean;
  lignes: RegleRepartitionLigne[];
}

export interface RegleRepartitionLigneCreate {
  axe_id: number;
  section_id?: number | null;
  pourcentage?: number | null;
  poids?: number | null;
}

export interface RegleRepartitionCreateRequest {
  libelle: string;
  type_cle: TypeCleRepartition;
  axe_cible_id?: number | null;
  compte_prefix?: string | null;
  is_active?: boolean;
  lignes: RegleRepartitionLigneCreate[];
}

export interface RegleRepartitionUpdateRequest {
  libelle?: string;
  type_cle?: TypeCleRepartition;
  axe_cible_id?: number | null;
  compte_prefix?: string | null;
  is_active?: boolean;
  lignes?: RegleRepartitionLigneCreate[];
}

export interface RepartitionPeriodeParams {
  date_debut?: string | null;
  date_fin?: string | null;
}

export interface SimulationPreviewLigne {
  axe_id: number;
  section_id?: number | null;
  pourcentage: number;
  montant_reparti: number;
  axe_code?: string | null;
  section_code?: string | null;
}

export interface SimulationPreviewEcriture {
  ecriture_id: number;
  reference: string;
  libelle: string;
  montant: number;
  lignes: SimulationPreviewLigne[];
  skipped: boolean;
  skip_reason?: string | null;
}

export interface SimulationRepartitionResult {
  nb_cibles: number;
  nb_traitees: number;
  nb_ignorees: number;
  montant_total: number;
  previews: SimulationPreviewEcriture[];
  warnings: string[];
}

export interface ExecutionRepartitionResult extends SimulationRepartitionResult {
  execution_id: number;
}

export interface ExecutionRepartitionSummary {
  id: number;
  mode: string;
  nb_cibles: number;
  nb_traitees: number;
  nb_ignorees: number;
  montant_total: number;
  executed_at: string;
  executed_by: number;
}

export interface ExecutionRepartitionDetail {
  id: number;
  regle_id: number;
  mode: string;
  nb_cibles: number;
  nb_traitees: number;
  nb_ignorees: number;
  montant_total: number;
  executed_at: string;
  warnings: string[];
  lignes: {
    ecriture_source_id: number;
    repartition_id: number | null;
    montant_source: number;
    detail: SimulationPreviewEcriture;
  }[];
}

export interface ExerciceComptable {
  id: number;
  annee: number;
  date_debut: string;
  date_fin: string;
  statut: ExerciceStatut;
  date_cloture: string | null;
  clos_par_id: number | null;
  resultat_net: number | null;
  ecritures_resultat_generees: boolean;
  report_a_nouveau_genere: boolean;
  created_at: string;
  updated_at: string;
}

export interface ExerciceComptableCreate {
  annee: number;
  date_debut: string;
  date_fin: string;
}

export interface PreviewCloture {
  resultat_net: number;
  total_charges: number;
  total_produits: number;
  nb_ecritures_charges: number;
  nb_ecritures_produits: number;
  warnings: string[];
}

export interface PeriodeComptable {
  id: number;
  libelle: string;
  exercice: number;
  mois_debut: number;
  mois_fin: number;
  is_closed: boolean;
  closed_at?: string;
  closed_by_id?: number;
}

export interface PeriodeComptableCreateRequest {
  libelle: string;
  exercice: number;
  mois_debut: number;
  mois_fin: number;
}

export interface PlanComptableInfo {
  plan: PlanComptableCode;
  libelle: string;
  version?: string;
  locale?: string;
  numero_pattern?: string;
  seed_version?: number;
}

export interface PlanComptableUpdateRequest { plan: PlanComptableCode; }

export interface ParametresSociete {
  id: number;
  nom: string;
  adresse: string;
  siret?: string | null;
  tva_intracom?: string | null;
  rccm?: string | null;
  numero_contribuable?: string | null;
  pays?: string | null;
  devise?: string | null;
  logo_url?: string | null;
  logo_icon_url?: string | null;
  favicon_url?: string | null;
  updated_at: string;
}

export interface ParametresSocieteUpdate {
  nom: string;
  adresse: string;
  siret?: string | null;
  tva_intracom?: string | null;
  rccm?: string | null;
  numero_contribuable?: string | null;
  pays?: string | null;
  devise?: string | null;
  logo_url?: string | null;
}
