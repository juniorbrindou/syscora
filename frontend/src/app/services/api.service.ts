import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';

import {
  ApiResponse, AxeAnalytique, AxeCreateRequest, Balance, Budget, BudgetCreateRequest,
  BudgetVsReel,   CompteAnalytique, CompteCreateRequest, CompteGeneral, ClasseComptable,
  EcritureAnalytique, EcritureCreateRequest, EcritureGL, EcritureGLCreate, EvolutionItem,
  Facture, FactureCreateRequest, Journal, KPIs, MenuItem, PaginatedResponse, RepartitionItem, Resultat,
  TauxTVA, Tiers, TiersCreateRequest, Token, LoginResponse, User, AuditLog,
  CompteBancaire, CompteBancaireCreateRequest, TransactionBancaire, ImportBancaireResult,
  RapprochementSuggestionsResponse, RapprochementAutoResponse,
  PeriodeComptable, PeriodeComptableCreateRequest, RevisionBudget, RevisionBudgetCreateRequest,
  Paiement, PaiementCreateRequest, Bilan, PlanComptableInfo, PlanComptableUpdateRequest,
  ParametresSociete, ParametresSocieteUpdate,
  LigneNonLettree, LettrageCreateRequest, LettrageResponse,
  SectionAnalytique, SectionCreateRequest, SectionUpdateRequest,
  RepartitionAnalytique, RepartitionCreateRequest,
  RegleRepartition, RegleRepartitionCreateRequest, RegleRepartitionUpdateRequest,
  RepartitionPeriodeParams, SimulationRepartitionResult, ExecutionRepartitionResult,
  ExecutionRepartitionSummary, ExecutionRepartitionDetail,
  CompteGeneralCreateRequest, CompteGeneralUpdateRequest, TauxTVACreateRequest,
  ExerciceComptable, ExerciceComptableCreate, PreviewCloture,
  PnlAnalytiqueResponse, BalanceAnalytiqueResponse, BudgetReelResponse,
  EvolutionNn1Response, ExportFormat,
  Avoir, AvoirCreate,
  FactureRetardInfo, RelanceClient, RelanceClientCreate, TemplatesRelanceResponse,
} from '../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  // ── Auth ──────────────────────────────────────────────────────────────────

  login(email: string, password: string, tenantSlug?: string): Observable<any> {
    const body: any = { email, password };
    if (tenantSlug) body.tenant_slug = tenantSlug;
    return this.http.post<any>(`${API}/auth/login`, body);
  }

  loginWithTenant(email: string, password: string, tenantSlug: string): Observable<any> {
    return this.http.post<any>(`${API}/auth/login`, { email, password, tenant_slug: tenantSlug });
  }

  switchTenant(tenantSlug: string): Observable<any> {
    return this.http.post<any>(`${API}/auth/switch-tenant`, { tenant_slug: tenantSlug });
  }

  getTenantInfo(): Observable<any> {
    return this.http.get<any>(`${API}/me/tenant-info`);
  }

  forgotPassword(email: string): Observable<void> {
    return this.http.post<ApiResponse<void>>(`${API}/auth/forgot-password`, { email }).pipe(
      map(() => undefined)
    );
  }

  resetPassword(payload: any): Observable<void> {
    return this.http.post<ApiResponse<void>>(`${API}/auth/reset-password`, payload).pipe(
      map(() => undefined)
    );
  }

  verifyEmail(token: string, newPassword?: string): Observable<void> {
    const body: { token: string; new_password?: string } = { token };
    if (newPassword) {
      body.new_password = newPassword;
    }
    return this.http.post<ApiResponse<void>>(`${API}/auth/verify-email`, body).pipe(
      map(() => undefined)
    );
  }

  resendVerification(email: string): Observable<void> {
    return this.http.post<ApiResponse<void>>(`${API}/auth/resend-verification`, { email }).pipe(
      map(() => undefined)
    );
  }

  getMe(): Observable<User> {
    return this.http.get<ApiResponse<User>>(`${API}/auth/me`).pipe(map(r => r.data));
  }

  // ── SuperAdmin ────────────────────────────────────────────────────────────

  getSuperadminTenants(): Observable<any> {
    return this.http.get<any>(`${API}/superadmin/tenants`);
  }

  getSuperadminTenant(slug: string): Observable<any> {
    return this.http.get<any>(`${API}/superadmin/tenants/${slug}`);
  }

  createSuperadminTenant(payload: {
    name: string; slug: string; plan: string;
    admin_email: string; admin_password: string; demo_data: boolean;
  }): Observable<any> {
    return this.http.post<any>(`${API}/superadmin/tenants`, payload);
  }

  suspendTenant(slug: string): Observable<any> {
    return this.http.put<any>(`${API}/superadmin/tenants/${slug}/suspend`, {});
  }

  activateTenant(slug: string): Observable<any> {
    return this.http.put<any>(`${API}/superadmin/tenants/${slug}/activate`, {});
  }

  getAuditLogs(skip = 0, limit = 50, resourceType?: string): Observable<PaginatedResponse<AuditLog>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (resourceType) params = params.set('resource_type', resourceType);
    return this.http.get<PaginatedResponse<AuditLog>>(`${API}/audit-logs`, { params });
  }

  updateMe(payload: { full_name?: string; email?: string }): Observable<User> {
    return this.http.put<ApiResponse<User>>(`${API}/me`, payload).pipe(map(r => r.data));
  }

  changePassword(current_password: string, new_password: string): Observable<void> {
    return this.http.put<ApiResponse<void>>(`${API}/me/password`, { current_password, new_password }).pipe(map(() => undefined));
  }

  // ── Comptes analytiques ───────────────────────────────────────────────────

  getComptes(): Observable<CompteAnalytique[]> {
    return this.http.get<PaginatedResponse<CompteAnalytique>>(`${API}/comptes`).pipe(map(res => res.data));
  }

  createCompte(payload: CompteCreateRequest): Observable<CompteAnalytique> {
    return this.http.post<ApiResponse<CompteAnalytique>>(`${API}/comptes`, payload).pipe(map(res => res.data));
  }

  updateCompte(id: number, payload: Partial<CompteCreateRequest & { is_active: boolean }>): Observable<CompteAnalytique> {
    return this.http.put<ApiResponse<CompteAnalytique>>(`${API}/comptes/${id}`, payload).pipe(map(res => res.data));
  }

  deleteCompte(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/comptes/${id}`);
  }

  // ── Axes analytiques ──────────────────────────────────────────────────────

  getAxes(): Observable<AxeAnalytique[]> {
    return this.http.get<PaginatedResponse<AxeAnalytique>>(`${API}/axes`).pipe(map(res => res.data));
  }

  createAxe(payload: AxeCreateRequest): Observable<AxeAnalytique> {
    return this.http.post<ApiResponse<AxeAnalytique>>(`${API}/axes`, payload).pipe(map(res => res.data));
  }

  updateAxe(id: number, payload: Partial<AxeCreateRequest & { is_active: boolean }>): Observable<AxeAnalytique> {
    return this.http.put<ApiResponse<AxeAnalytique>>(`${API}/axes/${id}`, payload).pipe(map(res => res.data));
  }

  deleteAxe(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/axes/${id}`);
  }

  // ── Écritures analytiques ─────────────────────────────────────────────────

  getEcritures(skip = 0, limit = 50, compteId?: number, axeId?: number): Observable<EcritureAnalytique[]> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (compteId != null) params = params.set('compte_id', compteId);
    if (axeId != null) params = params.set('axe_id', axeId);
    return this.http.get<PaginatedResponse<EcritureAnalytique>>(`${API}/ecritures`, { params }).pipe(map(res => res.data));
  }

  createEcriture(payload: EcritureCreateRequest): Observable<EcritureAnalytique> {
    return this.http.post<ApiResponse<EcritureAnalytique>>(`${API}/ecritures`, payload).pipe(map(res => res.data));
  }

  // ── Plan Comptable Général ────────────────────────────────────────────────

  getClasses(): Observable<ClasseComptable[]> {
    return this.http.get<ApiResponse<ClasseComptable[]>>(`${API}/pcg/classes`).pipe(map(r => r.data));
  }

  getPcgPlan(): Observable<PlanComptableInfo> {
    return this.http.get<ApiResponse<PlanComptableInfo>>(`${API}/pcg/plan`).pipe(map(r => r.data));
  }

  getComptesGeneraux(params?: { classe_id?: number; search?: string; skip?: number; limit?: number }): Observable<PaginatedResponse<CompteGeneral>> {
    let p = new HttpParams().set('limit', params?.limit ?? 200);
    if (params?.classe_id) p = p.set('classe_id', params.classe_id);
    if (params?.search) p = p.set('search', params.search);
    if (params?.skip) p = p.set('skip', params.skip);
    return this.http.get<PaginatedResponse<CompteGeneral>>(`${API}/pcg/comptes`, { params: p });
  }

  getTauxTVA(): Observable<TauxTVA[]> {
    return this.http.get<ApiResponse<TauxTVA[]>>(`${API}/pcg/tva`).pipe(map(r => r.data));
  }

  // ── Grand Livre ───────────────────────────────────────────────────────────

  getJournaux(): Observable<Journal[]> {
    return this.http.get<ApiResponse<Journal[]>>(`${API}/journaux`).pipe(map(r => r.data));
  }

  getEcrituresGL(skip = 0, limit = 50, journalId?: number): Observable<PaginatedResponse<EcritureGL>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (journalId) params = params.set('journal_id', journalId);
    return this.http.get<PaginatedResponse<EcritureGL>>(`${API}/grand-livre`, { params });
  }

  createEcritureGL(payload: EcritureGLCreate): Observable<EcritureGL> {
    return this.http.post<ApiResponse<EcritureGL>>(`${API}/grand-livre`, payload).pipe(map(r => r.data));
  }

  deleteEcritureGL(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/grand-livre/${id}`);
  }

  // ── Tiers ─────────────────────────────────────────────────────────────────

  getTiers(skip = 0, limit = 50, type?: string, search?: string): Observable<PaginatedResponse<Tiers>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (type) params = params.set('type', type);
    if (search) params = params.set('search', search);
    return this.http.get<PaginatedResponse<Tiers>>(`${API}/tiers`, { params });
  }

  createTiers(payload: TiersCreateRequest): Observable<Tiers> {
    return this.http.post<ApiResponse<Tiers>>(`${API}/tiers`, payload).pipe(map(r => r.data));
  }

  updateTiers(id: number, payload: Partial<TiersCreateRequest & { is_active: boolean }>): Observable<Tiers> {
    return this.http.put<ApiResponse<Tiers>>(`${API}/tiers/${id}`, payload).pipe(map(r => r.data));
  }

  deleteTiers(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/tiers/${id}`);
  }

  // ── Facturation ───────────────────────────────────────────────────────────

  getFactures(skip = 0, limit = 50, type?: string, statut?: string): Observable<PaginatedResponse<Facture>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (type) params = params.set('type', type);
    if (statut) params = params.set('statut', statut);
    return this.http.get<PaginatedResponse<Facture>>(`${API}/factures`, { params });
  }

  createFacture(payload: FactureCreateRequest): Observable<Facture> {
    return this.http.post<ApiResponse<Facture>>(`${API}/factures`, payload).pipe(map(r => r.data));
  }

  emettreFacture(id: number): Observable<Facture> {
    return this.http.patch<ApiResponse<Facture>>(`${API}/factures/${id}/emettre`, {}).pipe(map(r => r.data));
  }

  annulerFacture(id: number): Observable<void> {
    return this.http.patch<ApiResponse<void>>(`${API}/factures/${id}/annuler`, {}).pipe(map(() => undefined));
  }

  listPaiements(factureId: number): Observable<Paiement[]> {
    return this.http.get<ApiResponse<Paiement[]>>(`${API}/factures/${factureId}/paiements`).pipe(map(r => r.data));
  }

  createPaiement(factureId: number, payload: PaiementCreateRequest): Observable<Paiement> {
    return this.http.post<ApiResponse<Paiement>>(`${API}/factures/${factureId}/paiements`, payload).pipe(map(r => r.data));
  }

  cancelPaiement(paiementId: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/paiements/${paiementId}`).pipe(map(() => undefined));
  }

  downloadFacturePdf(id: number): Observable<Blob> {
    return this.http.get(`${API}/factures/${id}/pdf`, { responseType: 'blob' });
  }

  // ── Budget ────────────────────────────────────────────────────────────────

  getBudgets(exercice?: number): Observable<PaginatedResponse<Budget>> {
    let params = new HttpParams();
    if (exercice) params = params.set('exercice', exercice);
    return this.http.get<PaginatedResponse<Budget>>(`${API}/budgets`, { params });
  }

  createBudget(payload: BudgetCreateRequest): Observable<Budget> {
    return this.http.post<ApiResponse<Budget>>(`${API}/budgets`, payload).pipe(map(r => r.data));
  }

  getBudgetComparaison(id: number): Observable<BudgetVsReel> {
    return this.http.get<ApiResponse<BudgetVsReel>>(`${API}/budgets/${id}/comparaison`).pipe(map(r => r.data));
  }

  lockBudget(id: number): Observable<void> {
    return this.http.patch<ApiResponse<void>>(`${API}/budgets/${id}/lock`, {}).pipe(map(() => undefined));
  }

  listBudgetRevisions(id: number, skip = 0, limit = 50): Observable<PaginatedResponse<RevisionBudget>> {
    const params = new HttpParams().set('skip', skip).set('limit', limit);
    return this.http.get<PaginatedResponse<RevisionBudget>>(`${API}/budgets/${id}/revisions`, { params });
  }

  createBudgetRevision(id: number, payload: RevisionBudgetCreateRequest): Observable<RevisionBudget> {
    return this.http.post<ApiResponse<RevisionBudget>>(`${API}/budgets/${id}/revisions`, payload).pipe(map(r => r.data));
  }

  validerBudgetRevision(id: number): Observable<RevisionBudget> {
    return this.http.patch<ApiResponse<RevisionBudget>>(`${API}/revisions/${id}/valider`, {}).pipe(map(r => r.data));
  }

  annulerBudgetRevision(id: number): Observable<RevisionBudget> {
    return this.http.patch<ApiResponse<RevisionBudget>>(`${API}/revisions/${id}/annuler`, {}).pipe(map(r => r.data));
  }

  // ── Rapports ──────────────────────────────────────────────────────────────

  getBalance(exercice: number, mois_debut = 1, mois_fin = 12): Observable<Balance> {
    const params = new HttpParams().set('exercice', exercice).set('mois_debut', mois_debut).set('mois_fin', mois_fin);
    return this.http.get<ApiResponse<Balance>>(`${API}/rapports/balance`, { params }).pipe(map(r => r.data));
  }

  getResultat(exercice: number): Observable<Resultat> {
    return this.http.get<ApiResponse<Resultat>>(`${API}/rapports/resultat`, { params: new HttpParams().set('exercice', exercice) }).pipe(map(r => r.data));
  }

  getBilan(exercice: number): Observable<Bilan> {
    return this.http.get<ApiResponse<Bilan>>(`${API}/rapports/bilan`, { params: new HttpParams().set('exercice', exercice) }).pipe(map(r => r.data));
  }

  downloadFec(exercice: number): Observable<Blob> {
    return this.http.get(`${API}/rapports/fec`, {
      params: new HttpParams().set('exercice', exercice),
      responseType: 'blob',
    });
  }

  getFecUrl(exercice: number): string {
    return `${API}/rapports/fec?exercice=${exercice}`;
  }

  // ── Dashboard ─────────────────────────────────────────────────────────────

  getKPIs(): Observable<KPIs> {
    return this.http.get<ApiResponse<KPIs>>(`${API}/dashboard/kpis`).pipe(map(res => res.data));
  }

  getRepartition(): Observable<RepartitionItem[]> {
    return this.http.get<ApiResponse<RepartitionItem[]>>(`${API}/dashboard/repartition`).pipe(map(res => res.data));
  }

  getEvolution(): Observable<EvolutionItem[]> {
    return this.http.get<ApiResponse<EvolutionItem[]>>(`${API}/dashboard/evolution`).pipe(map(res => res.data));
  }

  getMenu(): Observable<MenuItem[]> {
    return this.http.get<ApiResponse<MenuItem[]>>(`${API}/menu`).pipe(map(res => res.data));
  }

  // ── Utilisateurs ─────────────────────────────────────────────────────────

  getUsers(skip = 0, limit = 50): Observable<PaginatedResponse<User>> {
    const params = new HttpParams().set('skip', skip).set('limit', limit);
    return this.http.get<PaginatedResponse<User>>(`${API}/users`, { params });
  }

  createUser(payload: any): Observable<User> {
    return this.http.post<ApiResponse<User>>(`${API}/users`, payload).pipe(map(res => res.data));
  }

  updateUser(id: number, payload: any): Observable<User> {
    return this.http.put<ApiResponse<User>>(`${API}/users/${id}`, payload).pipe(map(res => res.data));
  }

  resetUserPassword(id: number, payload: any): Observable<void> {
    return this.http.put<ApiResponse<void>>(`${API}/users/${id}/password`, payload).pipe(map(() => undefined));
  }

  // ── Trésorerie ────────────────────────────────────────────────────────────

  getComptesBancaires(): Observable<CompteBancaire[]> {
    return this.http.get<ApiResponse<CompteBancaire[]>>(`${API}/comptes-bancaires`).pipe(map(r => r.data));
  }

  createCompteBancaire(payload: CompteBancaireCreateRequest): Observable<CompteBancaire> {
    return this.http.post<ApiResponse<CompteBancaire>>(`${API}/comptes-bancaires`, payload).pipe(map(r => r.data));
  }

  getTransactionsBancaires(
    compteId: number,
    skip = 0,
    limit = 50,
    isReconciled?: boolean,
  ): Observable<PaginatedResponse<TransactionBancaire>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (isReconciled !== undefined) params = params.set('is_reconciled', isReconciled);
    return this.http.get<PaginatedResponse<TransactionBancaire>>(
      `${API}/comptes-bancaires/${compteId}/transactions`,
      { params },
    );
  }

  importReleveBancaire(
    compteId: number,
    format: 'csv' | 'ofx' | 'mt940',
    file: File,
  ): Observable<ApiResponse<ImportBancaireResult>> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<ApiResponse<ImportBancaireResult>>(
      `${API}/comptes-bancaires/${compteId}/import-${format}`,
      formData,
    );
  }

  getRapprochementSuggestions(
    compteId: number,
    body: { date_debut?: string; date_fin?: string; montant_tolerance?: number } = {},
  ): Observable<RapprochementSuggestionsResponse> {
    return this.http.post<ApiResponse<RapprochementSuggestionsResponse>>(
      `${API}/comptes-bancaires/${compteId}/rapprochement/suggestions`,
      body,
    ).pipe(map(r => r.data));
  }

  runRapprochementAuto(
    compteId: number,
    body: { score_min?: number; dry_run?: boolean; montant_tolerance?: number } = {},
  ): Observable<RapprochementAutoResponse> {
    return this.http.post<ApiResponse<RapprochementAutoResponse>>(
      `${API}/comptes-bancaires/${compteId}/rapprochement/auto`,
      body,
    ).pipe(map(r => r.data));
  }

  reconcilierTransaction(
    txId: number,
    ligneEcritureId: number,
    force = false,
  ): Observable<void> {
    let params = new HttpParams().set('ligne_ecriture_id', ligneEcritureId);
    if (force) params = params.set('force', true);
    return this.http.patch<ApiResponse<void>>(`${API}/transactions/${txId}/reconcilier`, null, { params }).pipe(
      map(() => undefined),
    );
  }

  // ── Périodes comptables ────────────────────────────────────────────────────

  getPeriodes(skip = 0, limit = 50, exercice?: number): Observable<PaginatedResponse<PeriodeComptable>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (exercice) params = params.set('exercice', exercice);
    return this.http.get<PaginatedResponse<PeriodeComptable>>(`${API}/periodes`, { params });
  }

  createPeriode(payload: PeriodeComptableCreateRequest): Observable<PeriodeComptable> {
    return this.http.post<ApiResponse<PeriodeComptable>>(`${API}/periodes`, payload).pipe(map(r => r.data));
  }

  cloturerPeriode(id: number): Observable<PeriodeComptable> {
    return this.http.patch<ApiResponse<PeriodeComptable>>(`${API}/periodes/${id}/cloturer`, {}).pipe(map(r => r.data));
  }

  reouvrirPeriode(id: number, motif: string): Observable<PeriodeComptable> {
    return this.http.patch<ApiResponse<PeriodeComptable>>(`${API}/periodes/${id}/reouvrir`, { motif }).pipe(map(r => r.data));
  }

  // ── Paramètres société ─────────────────────────────────────────────────────

  getParametresSociete(): Observable<ParametresSociete> {
    return this.http.get<ApiResponse<ParametresSociete>>(`${API}/parametres-societe`).pipe(map(r => r.data));
  }

  updateParametresSociete(payload: ParametresSocieteUpdate): Observable<ParametresSociete> {
    return this.http.put<ApiResponse<ParametresSociete>>(`${API}/parametres-societe`, payload).pipe(map(r => r.data));
  }

  uploadLogoSociete(file: File): Observable<ParametresSociete> {
    const fd = new FormData();
    fd.append('file', file);
    return this.http.post<ApiResponse<ParametresSociete>>(`${API}/parametres-societe/logo`, fd).pipe(map(r => r.data));
  }

  deleteLogoSociete(): Observable<ParametresSociete> {
    return this.http.delete<ApiResponse<ParametresSociete>>(`${API}/parametres-societe/logo`).pipe(map(r => r.data));
  }

  // ── Lettrage GL ────────────────────────────────────────────────────────────

  getLignesNonLettrees(
    compteId: number,
    skip = 0,
    limit = 100,
    includeLettrees = false,
  ): Observable<PaginatedResponse<LigneNonLettree>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit).set('include_lettrees', includeLettrees);
    return this.http.get<PaginatedResponse<LigneNonLettree>>(
      `${API}/comptes-generaux/${compteId}/non-lettrees`,
      { params },
    );
  }

  creerLettrage(payload: LettrageCreateRequest): Observable<LettrageResponse> {
    return this.http.post<ApiResponse<LettrageResponse>>(`${API}/lettrage`, payload).pipe(map(r => r.data));
  }

  supprimerLettrage(compteId: number, lettre: string): Observable<void> {
    const params = new HttpParams().set('compte_id', compteId).set('lettre', lettre);
    return this.http.delete<ApiResponse<void>>(`${API}/lettrage`, { params }).pipe(map(() => undefined));
  }

  // ── Sections analytiques ───────────────────────────────────────────────────

  getSections(skip = 0, limit = 100, axeId?: number): Observable<PaginatedResponse<SectionAnalytique>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (axeId) params = params.set('axe_id', axeId);
    return this.http.get<PaginatedResponse<SectionAnalytique>>(`${API}/sections`, { params });
  }

  createSection(payload: SectionCreateRequest): Observable<SectionAnalytique> {
    return this.http.post<ApiResponse<SectionAnalytique>>(`${API}/sections`, payload).pipe(map(r => r.data));
  }

  updateSection(id: number, payload: SectionUpdateRequest): Observable<SectionAnalytique> {
    return this.http.put<ApiResponse<SectionAnalytique>>(`${API}/sections/${id}`, payload).pipe(map(r => r.data));
  }

  deleteSection(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/sections/${id}`).pipe(map(() => undefined));
  }

  // ── Répartitions analytiques ───────────────────────────────────────────────

  getRepartitionByEcriture(ecritureId: number): Observable<RepartitionAnalytique> {
    return this.http.get<ApiResponse<RepartitionAnalytique>>(`${API}/repartitions/${ecritureId}`).pipe(map(r => r.data));
  }

  createRepartition(payload: RepartitionCreateRequest): Observable<RepartitionAnalytique> {
    return this.http.post<ApiResponse<RepartitionAnalytique>>(`${API}/repartitions`, payload).pipe(map(r => r.data));
  }

  deleteRepartition(repartitionId: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/repartitions/${repartitionId}`).pipe(map(() => undefined));
  }

  // ── Règles répartition automatique (Epic 4) ────────────────────────────────

  getReglesRepartition(skip = 0, limit = 100, isActive?: boolean): Observable<PaginatedResponse<RegleRepartition>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (isActive !== undefined) params = params.set('is_active', isActive);
    return this.http.get<PaginatedResponse<RegleRepartition>>(`${API}/regles-repartition`, { params });
  }

  getRegleRepartition(id: number): Observable<RegleRepartition> {
    return this.http.get<ApiResponse<RegleRepartition>>(`${API}/regles-repartition/${id}`).pipe(map(r => r.data));
  }

  createRegleRepartition(payload: RegleRepartitionCreateRequest): Observable<RegleRepartition> {
    return this.http.post<ApiResponse<RegleRepartition>>(`${API}/regles-repartition`, payload).pipe(map(r => r.data));
  }

  updateRegleRepartition(id: number, payload: RegleRepartitionUpdateRequest): Observable<RegleRepartition> {
    return this.http.put<ApiResponse<RegleRepartition>>(`${API}/regles-repartition/${id}`, payload).pipe(map(r => r.data));
  }

  deleteRegleRepartition(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/regles-repartition/${id}`).pipe(map(() => undefined));
  }

  duplicateRegleRepartition(id: number): Observable<RegleRepartition> {
    return this.http.post<ApiResponse<RegleRepartition>>(`${API}/regles-repartition/${id}/duplicate`, {}).pipe(map(r => r.data));
  }

  simulerRepartition(regleId: number, params: RepartitionPeriodeParams = {}): Observable<SimulationRepartitionResult> {
    return this.http.post<ApiResponse<SimulationRepartitionResult>>(`${API}/regles-repartition/${regleId}/simuler`, params).pipe(map(r => r.data));
  }

  executerRepartition(regleId: number, params: RepartitionPeriodeParams = {}): Observable<ExecutionRepartitionResult> {
    return this.http.post<ApiResponse<ExecutionRepartitionResult>>(`${API}/regles-repartition/${regleId}/executer`, params).pipe(map(r => r.data));
  }

  getExecutionsRepartition(regleId: number, skip = 0, limit = 20): Observable<PaginatedResponse<ExecutionRepartitionSummary>> {
    const params = new HttpParams().set('skip', skip).set('limit', limit);
    return this.http.get<PaginatedResponse<ExecutionRepartitionSummary>>(`${API}/regles-repartition/${regleId}/executions`, { params });
  }

  getExecutionDetail(executionId: number): Observable<ExecutionRepartitionDetail> {
    return this.http.get<ApiResponse<ExecutionRepartitionDetail>>(`${API}/executions-repartition/${executionId}`).pipe(map(r => r.data));
  }

  // ── Exercices comptables & clôture (Epic 5) ────────────────────────────────

  getExercices(params?: { annee?: number; statut?: string }): Observable<PaginatedResponse<ExerciceComptable>> {
    let httpParams = new HttpParams();
    if (params?.annee !== undefined) httpParams = httpParams.set('annee', params.annee);
    if (params?.statut) httpParams = httpParams.set('statut', params.statut);
    return this.http.get<PaginatedResponse<ExerciceComptable>>(`${API}/exercices/`, { params: httpParams });
  }

  getExercice(id: number): Observable<ApiResponse<ExerciceComptable>> {
    return this.http.get<ApiResponse<ExerciceComptable>>(`${API}/exercices/${id}`);
  }

  createExercice(data: ExerciceComptableCreate): Observable<ApiResponse<ExerciceComptable>> {
    return this.http.post<ApiResponse<ExerciceComptable>>(`${API}/exercices/`, data);
  }

  updateExercice(id: number, data: Partial<ExerciceComptableCreate>): Observable<ApiResponse<ExerciceComptable>> {
    return this.http.put<ApiResponse<ExerciceComptable>>(`${API}/exercices/${id}`, data);
  }

  previewCloture(id: number): Observable<ApiResponse<PreviewCloture>> {
    return this.http.get<ApiResponse<PreviewCloture>>(`${API}/exercices/${id}/preview-cloture`);
  }

  executerCloture(id: number): Observable<ApiResponse<ExerciceComptable>> {
    return this.http.post<ApiResponse<ExerciceComptable>>(`${API}/exercices/${id}/cloture`, {});
  }

  annulerCloture(id: number): Observable<ApiResponse<ExerciceComptable>> {
    return this.http.post<ApiResponse<ExerciceComptable>>(`${API}/exercices/${id}/annuler-cloture`, {});
  }

  // ── Rapports analytiques & exports (Epic 5) ────────────────────────────────

  private toParams(obj: Record<string, string | number | boolean | undefined>): HttpParams {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(obj)) {
      if (value !== undefined && value !== null && value !== '') params = params.set(key, value);
    }
    return params;
  }

  getPnlAnalytique(params: {
    date_debut: string; date_fin: string; axe_id?: number; groupe_par?: string;
  }): Observable<ApiResponse<PnlAnalytiqueResponse>> {
    return this.http.get<ApiResponse<PnlAnalytiqueResponse>>(
      `${API}/rapports/analytique/pnl`, { params: this.toParams(params) },
    );
  }

  getBalanceAnalytique(params: {
    date_debut: string; date_fin: string; axe_id?: number; compte_type?: string; avec_solde_nul?: boolean;
  }): Observable<ApiResponse<BalanceAnalytiqueResponse>> {
    return this.http.get<ApiResponse<BalanceAnalytiqueResponse>>(
      `${API}/rapports/analytique/balance`, { params: this.toParams(params) },
    );
  }

  getBudgetReelMultiPeriodes(params: {
    annee: number; budget_id?: number; axe_id?: number; granularite?: string;
  }): Observable<ApiResponse<BudgetReelResponse>> {
    return this.http.get<ApiResponse<BudgetReelResponse>>(
      `${API}/rapports/analytique/budget-reel`, { params: this.toParams(params) },
    );
  }

  getEvolutionNvsN1(params: {
    annee: number; axe_id?: number; granularite?: string;
  }): Observable<ApiResponse<EvolutionNn1Response>> {
    return this.http.get<ApiResponse<EvolutionNn1Response>>(
      `${API}/rapports/analytique/evolution-n-n1`, { params: this.toParams(params) },
    );
  }

  exportPnlAnalytique(params: {
    date_debut: string; date_fin: string; axe_id?: number; format?: ExportFormat;
  }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/pnl/export`, {
      params: this.toParams(params), responseType: 'blob',
    });
  }

  exportBalanceAnalytique(params: {
    date_debut: string; date_fin: string; axe_id?: number; format?: ExportFormat;
  }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/balance/export`, {
      params: this.toParams(params), responseType: 'blob',
    });
  }

  exportBudgetReel(params: {
    annee: number; budget_id?: number; axe_id?: number; granularite?: string;
  }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/budget-reel/export`, {
      params: this.toParams(params), responseType: 'blob',
    });
  }

  exportEcritures(params: {
    compte_id?: number; axe_id?: number; date_debut?: string; date_fin?: string; format?: ExportFormat;
  } = {}): Observable<Blob> {
    return this.http.get(`${API}/ecritures/export`, {
      params: this.toParams(params), responseType: 'blob',
    });
  }

  exportFactures(params: {
    type?: string; statut?: string; tiers_id?: number; format?: ExportFormat;
  } = {}): Observable<Blob> {
    return this.http.get(`${API}/factures/export`, {
      params: this.toParams(params), responseType: 'blob',
    });
  }

  // ── Avoirs (Epic 5) ─────────────────────────────────────────────────────────

  getAvoirs(params: {
    skip?: number; limit?: number; tiers_id?: number; statut?: string;
    date_debut?: string; date_fin?: string;
  } = {}): Observable<PaginatedResponse<Avoir>> {
    return this.http.get<PaginatedResponse<Avoir>>(`${API}/avoirs`, { params: this.toParams(params) });
  }

  getAvoir(id: number): Observable<Avoir> {
    return this.http.get<ApiResponse<Avoir>>(`${API}/avoirs/${id}`).pipe(map(r => r.data));
  }

  createAvoir(data: AvoirCreate): Observable<Avoir> {
    return this.http.post<ApiResponse<Avoir>>(`${API}/avoirs`, data).pipe(map(r => r.data));
  }

  updateAvoir(id: number, data: Partial<AvoirCreate>): Observable<Avoir> {
    return this.http.put<ApiResponse<Avoir>>(`${API}/avoirs/${id}`, data).pipe(map(r => r.data));
  }

  deleteAvoir(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/avoirs/${id}`).pipe(map(() => undefined));
  }

  emettreAvoir(id: number): Observable<Avoir> {
    return this.http.post<ApiResponse<Avoir>>(`${API}/avoirs/${id}/emettre`, {}).pipe(map(r => r.data));
  }

  annulerAvoir(id: number): Observable<Avoir> {
    return this.http.post<ApiResponse<Avoir>>(`${API}/avoirs/${id}/annuler`, {}).pipe(map(r => r.data));
  }

  getPdfAvoir(id: number): Observable<Blob> {
    return this.http.get(`${API}/avoirs/${id}/pdf`, { responseType: 'blob' });
  }

  getAvoirsParFacture(factureId: number): Observable<Avoir[]> {
    return this.http.get<ApiResponse<Avoir[]>>(`${API}/avoirs/facture/${factureId}`).pipe(map(r => r.data));
  }

  // ── Relances clients (Epic 5) ───────────────────────────────────────────────

  getFacturesEnRetard(joursRetard = 0): Observable<FactureRetardInfo[]> {
    const params = new HttpParams().set('jours_retard', joursRetard);
    return this.http.get<ApiResponse<FactureRetardInfo[]>>(`${API}/relances/factures-en-retard`, { params })
      .pipe(map(r => r.data));
  }

  envoyerRelance(data: RelanceClientCreate): Observable<RelanceClient> {
    return this.http.post<ApiResponse<RelanceClient>>(`${API}/relances`, data).pipe(map(r => r.data));
  }

  getRelances(params: {
    skip?: number; limit?: number; tiers_id?: number; facture_id?: number;
    statut?: string; niveau?: number;
  } = {}): Observable<PaginatedResponse<RelanceClient>> {
    return this.http.get<PaginatedResponse<RelanceClient>>(`${API}/relances`, { params: this.toParams(params) });
  }

  getTemplatesRelance(): Observable<TemplatesRelanceResponse> {
    return this.http.get<ApiResponse<TemplatesRelanceResponse>>(`${API}/relances/templates`).pipe(map(r => r.data));
  }

  getRelancesParTiers(tiersId: number): Observable<RelanceClient[]> {
    return this.http.get<ApiResponse<RelanceClient[]>>(`${API}/relances/tiers/${tiersId}`).pipe(map(r => r.data));
  }

  // ── PCG admin ──────────────────────────────────────────────────────────────

  setPlanComptable(payload: PlanComptableUpdateRequest): Observable<PlanComptableInfo> {
    return this.http.put<ApiResponse<PlanComptableInfo>>(`${API}/pcg/plan`, payload).pipe(map(r => r.data));
  }

  createCompteGeneral(payload: CompteGeneralCreateRequest): Observable<CompteGeneral> {
    return this.http.post<ApiResponse<CompteGeneral>>(`${API}/pcg/comptes`, payload).pipe(map(r => r.data));
  }

  updateCompteGeneral(id: number, payload: CompteGeneralUpdateRequest): Observable<CompteGeneral> {
    return this.http.put<ApiResponse<CompteGeneral>>(`${API}/pcg/comptes/${id}`, payload).pipe(map(r => r.data));
  }

  createTauxTVA(payload: TauxTVACreateRequest): Observable<TauxTVA> {
    return this.http.post<ApiResponse<TauxTVA>>(`${API}/pcg/tva`, payload).pipe(map(r => r.data));
  }
}
