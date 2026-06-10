// ── Enums ────────────────────────────────────────────────────────────────────

export type Role = 'admin' | 'comptable' | 'manager';
export type TypeCompte = 'CHARGE' | 'PRODUIT' | 'NEUTRE';
export type TypeAxe = 'CENTRE_COUT' | 'PROJET' | 'DEPARTEMENT';
export type SensEcriture = 'DEBIT' | 'CREDIT';
export type TypeCompteGeneral = 'ACTIF' | 'PASSIF' | 'CHARGE' | 'PRODUIT' | 'BILAN';
export type TypeJournal = 'ACHATS' | 'VENTES' | 'BANQUE' | 'CAISSE' | 'OPERATIONS_DIVERSES';
export type TypeTiers = 'CLIENT' | 'FOURNISSEUR' | 'LES_DEUX';
export type PlanComptableCode = 'PCG' | 'SYSCOHADA';

// ── API Wrappers ──────────────────────────────────────────────────────────────

export interface PaginationMeta { total: number; skip: number; limit: number; }
export interface ApiResponse<T> { success: boolean; data: T; message?: string; }
export interface PaginatedResponse<T> { success: boolean; data: T[]; meta: PaginationMeta; message?: string; }
export interface ErrorDetail { code: string; detail?: string; }
export interface ErrorResponse { success: boolean; data: null; message: string; error?: ErrorDetail; trace_id?: string; }

// ── Utilisateurs ──────────────────────────────────────────────────────────────

export interface User {
  id: number; email: string; full_name: string; role: Role; is_active: boolean; created_at: string;
  permissions?: string[];
}
export interface LoginResponse { user: User; }
/** @deprecated JWT transporté uniquement via cookie HttpOnly */
export interface Token { access_token: string; token_type: string; user: User; }

// ── Multi-tenant ──────────────────────────────────────────────────────────────

export interface TenantInfo {
  slug: string;
  name: string;
  plan: 'PCG' | 'SYSCOHADA';
  status: 'active' | 'suspended' | 'trial' | 'archived';
}

export interface TenantListResponse {
  tenants: TenantInfo[];
}

export interface TenantInfoResponse {
  slug: string;
  name: string;
  plan: 'PCG' | 'SYSCOHADA';
  status: string;
  expires_at?: string | null;
}

// ── Audit ─────────────────────────────────────────────────────────────────────

export type ActionAudit = 'CREATE' | 'UPDATE' | 'DELETE' | 'LOGIN' | 'LOGOUT' | 'EXPORT';

export interface AuditLog {
  id: number;
  user_id?: number;
  user_email?: string;
  action: ActionAudit;
  resource_type: string;
  resource_id?: string;
  details?: string;
  ip_address?: string;
  created_at: string;
}

// ── Analytique (existant) ─────────────────────────────────────────────────────

export interface CompteAnalytique { id: number; code: string; libelle: string; type: TypeCompte; is_active: boolean; created_at: string; }
export interface AxeAnalytique { id: number; code: string; libelle: string; type: TypeAxe; is_active: boolean; created_at: string; }
export interface SectionAnalytique { id: number; code: string; libelle: string; axe_id: number; is_active: boolean; created_at: string; }

export interface EcritureAnalytique {
  id: number; reference: string; date_ecriture: string; libelle: string; montant: number;
  sens: SensEcriture; devise: string; compte_id: number; axe_id: number; user_id: number;
  created_at: string; compte?: CompteAnalytique; axe?: AxeAnalytique;
  repartition_auto_execution_id?: number | null;
}

// ── Plan Comptable Général ────────────────────────────────────────────────────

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

// ── Grand Livre ───────────────────────────────────────────────────────────────

export interface Journal { id: number; code: string; libelle: string; type: TypeJournal; is_active: boolean; }

export interface LigneEcriture {
  id: number; compte_id: number; libelle?: string;
  debit: number; credit: number; compte?: CompteGeneral;
}
export interface EcritureGL {
  id: number; reference: string; date_ecriture: string; libelle: string;
  journal_id: number; user_id: number; is_locked: boolean; created_at: string;
  journal?: Journal; lignes: LigneEcriture[];
}

// ── Tiers ─────────────────────────────────────────────────────────────────────

export interface Tiers {
  id: number; code: string; raison_sociale: string; type: TypeTiers;
  email?: string; telephone?: string; adresse?: string; siret?: string;
  compte_client_id?: number; compte_fournisseur_id?: number;
  is_active: boolean; created_at: string;
}

// ── Facturation ───────────────────────────────────────────────────────────────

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

// ── Budget ────────────────────────────────────────────────────────────────────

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

// ── Rapports ──────────────────────────────────────────────────────────────────

export interface BalanceLigne { compte_numero: string; compte_libelle: string; classe: number; debit_total: number; credit_total: number; solde_debiteur: number; solde_crediteur: number; }
export interface Balance { exercice: number; date_debut: string; date_fin: string; lignes: BalanceLigne[]; total_debit: number; total_credit: number; }

export interface ResultatLigne { compte_numero: string; compte_libelle: string; montant: number; }
export interface Resultat { exercice: number; charges: ResultatLigne[]; produits: ResultatLigne[]; total_charges: number; total_produits: number; resultat_net: number; }
export interface BilanSection { libelle: string; lignes: ResultatLigne[]; total: number; }
export interface Bilan { exercice: number; actif: BilanSection[]; passif: BilanSection[]; total_actif: number; total_passif: number; }

// ── Dashboard ─────────────────────────────────────────────────────────────────

export interface KPIs { total_charges: number; total_produits: number; resultat: number; nb_ecritures: number; nb_axes_actifs: number; }
export interface RepartitionItem { axe: string; type: string; montant: number; }
export interface EvolutionItem { mois: string; charges: number; produits: number; }

// ── Menus ─────────────────────────────────────────────────────────────────────

export interface MenuOptions { can_read: boolean; can_write?: boolean; can_delete?: boolean; }
export interface MenuItem { label: string; uri?: string; icon: string; ref: string; options?: MenuOptions; sub_menu?: MenuItem[]; }

// ── Payloads de création ──────────────────────────────────────────────────────

export interface LoginRequest { email: string; password: string; }
export interface CompteCreateRequest { code: string; libelle: string; type: TypeCompte; }
export interface AxeCreateRequest { code: string; libelle: string; type: TypeAxe; }
export interface EcritureCreateRequest { date_ecriture: string; libelle: string; montant: number; sens: SensEcriture; devise: string; compte_id: number; axe_id: number; }
export interface TiersCreateRequest { code: string; raison_sociale: string; type: TypeTiers; email?: string; telephone?: string; adresse?: string; siret?: string; }
export interface LigneGLCreate { compte_id: number; libelle?: string; debit: number; credit: number; }
export interface EcritureGLCreate { date_ecriture: string; libelle: string; journal_id: number; lignes: LigneGLCreate[]; }
export interface LigneFactureCreate { designation: string; quantite: number; prix_unitaire_ht: number; taux_tva_id: number; }
export interface FactureCreateRequest { tiers_id: number; type: string; date_facture: string; date_echeance?: string; lignes: LigneFactureCreate[]; }
export interface LigneBudgetCreate { compte_id: number; axe_id?: number; montant_prevu: number; notes?: string; }
export interface BudgetCreateRequest { libelle: string; exercice: number; type: string; lignes: LigneBudgetCreate[]; }

// ── Trésorerie ────────────────────────────────────────────────────────────────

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

// ── Périodes comptables ──────────────────────────────────────────────────────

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

// ── Plan comptable ───────────────────────────────────────────────────────────

export interface PlanComptableInfo {
  plan: PlanComptableCode;
  libelle: string;
  version?: string;
  locale?: string;
  numero_pattern?: string;
  seed_version?: number;
}

export interface PlanComptableUpdateRequest { plan: PlanComptableCode; }

// ── Paramètres société ───────────────────────────────────────────────────────

export interface ParametresSociete {
  id: number;
  nom: string;
  adresse: string;
  siret: string;
  tva_intracom: string;
  logo_url?: string | null;
  updated_at: string;
}

export interface ParametresSocieteUpdate {
  nom: string;
  adresse: string;
  siret: string;
  tva_intracom: string;
  logo_url?: string | null;
}

// ── Lettrage GL ──────────────────────────────────────────────────────────────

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

// ── Répartitions analytiques ─────────────────────────────────────────────────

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

// ── Règles répartition automatique (Epic 4) ───────────────────────────────────

export type TypeCleRepartition = 'FIXE' | 'PROPORTIONNEL_SECTION';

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

// ── Clôture d'exercice (Epic 5) ───────────────────────────────────────────────

export type ExerciceStatut = 'OUVERT' | 'EN_COURS_CLOTURE' | 'CLOS';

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

// ── Rapports analytiques & exports (Epic 5) ───────────────────────────────────

export type ExportFormat = 'xlsx' | 'csv';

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

// ── Avoirs (Epic 5) ───────────────────────────────────────────────────────────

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

// ── Relances clients (Epic 5) ─────────────────────────────────────────────────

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
