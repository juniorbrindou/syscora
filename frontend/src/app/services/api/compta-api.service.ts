import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, PaginatedResponse, CompteAnalytique, CompteCreateRequest, AxeAnalytique, AxeCreateRequest,
  EcritureAnalytique, EcritureCreateRequest, ClasseComptable, PlanComptableInfo, CompteGeneral,
  TauxTVA, Journal, EcritureGL, EcritureGLCreate, PlanComptableUpdateRequest, CompteGeneralCreateRequest,
  CompteGeneralUpdateRequest, TauxTVACreateRequest, LigneNonLettree, LettrageCreateRequest, LettrageResponse,
  SectionAnalytique, SectionCreateRequest, SectionUpdateRequest, RepartitionAnalytique, RepartitionCreateRequest,
  RegleRepartition, RegleRepartitionCreateRequest, RegleRepartitionUpdateRequest, RepartitionPeriodeParams,
  SimulationRepartitionResult, ExecutionRepartitionResult, ExecutionRepartitionSummary, ExecutionRepartitionDetail,
  PeriodeComptable, PeriodeComptableCreateRequest, ExerciceComptable, ExerciceComptableCreate, PreviewCloture
} from '../../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class ComptaApiService {
  private http = inject(HttpClient);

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

  getEcritures(skip = 0, limit = 50, compteId?: number, axeId?: number): Observable<EcritureAnalytique[]> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (compteId != null) params = params.set('compte_id', compteId);
    if (axeId != null) params = params.set('axe_id', axeId);
    return this.http.get<PaginatedResponse<EcritureAnalytique>>(`${API}/ecritures`, { params }).pipe(map(res => res.data));
  }
  createEcriture(payload: EcritureCreateRequest): Observable<EcritureAnalytique> {
    return this.http.post<ApiResponse<EcritureAnalytique>>(`${API}/ecritures`, payload).pipe(map(res => res.data));
  }

  getClasses(): Observable<ClasseComptable[]> {
    return this.http.get<ApiResponse<ClasseComptable[]>>(`${API}/pcg/classes`).pipe(map(r => r.data));
  }
  getPcgPlan(): Observable<PlanComptableInfo> {
    return this.http.get<ApiResponse<PlanComptableInfo>>(`${API}/pcg/plan`).pipe(map(r => r.data));
  }
  getComptesGeneraux(params?: { classe_id?: number; search?: string; prefixe?: string; skip?: number; limit?: number }): Observable<PaginatedResponse<CompteGeneral>> {
    let p = new HttpParams().set('limit', params?.limit ?? 200);
    if (params?.classe_id) p = p.set('classe_id', params.classe_id);
    if (params?.search) p = p.set('search', params.search);
    if (params?.prefixe) p = p.set('prefixe', params.prefixe);
    if (params?.skip) p = p.set('skip', params.skip);
    return this.http.get<PaginatedResponse<CompteGeneral>>(`${API}/pcg/comptes`, { params: p });
  }
  getTauxTVA(): Observable<TauxTVA[]> {
    return this.http.get<ApiResponse<TauxTVA[]>>(`${API}/pcg/tva`).pipe(map(r => r.data));
  }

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
  updateEcritureGL(id: number, payload: EcritureGLCreate): Observable<EcritureGL> {
    return this.http.put<ApiResponse<EcritureGL>>(`${API}/grand-livre/${id}`, payload).pipe(map(r => r.data));
  }
  annulerEcritureGL(id: number): Observable<EcritureGL> {
    return this.http.post<ApiResponse<EcritureGL>>(`${API}/grand-livre/${id}/annuler`, {}).pipe(map(r => r.data));
  }
  deleteEcritureGL(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/grand-livre/${id}`);
  }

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

  getLignesNonLettrees(compteId: number, skip = 0, limit = 100, includeLettrees = false): Observable<PaginatedResponse<LigneNonLettree>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit).set('include_lettrees', includeLettrees);
    return this.http.get<PaginatedResponse<LigneNonLettree>>(`${API}/comptes-generaux/${compteId}/non-lettrees`, { params });
  }
  creerLettrage(payload: LettrageCreateRequest): Observable<LettrageResponse> {
    return this.http.post<ApiResponse<LettrageResponse>>(`${API}/lettrage`, payload).pipe(map(r => r.data));
  }
  supprimerLettrage(compteId: number, lettre: string): Observable<void> {
    const params = new HttpParams().set('compte_id', compteId).set('lettre', lettre);
    return this.http.delete<ApiResponse<void>>(`${API}/lettrage`, { params }).pipe(map(() => undefined));
  }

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

  getRepartitionByEcriture(ecritureId: number): Observable<RepartitionAnalytique> {
    return this.http.get<ApiResponse<RepartitionAnalytique>>(`${API}/repartitions/${ecritureId}`).pipe(map(r => r.data));
  }
  createRepartition(payload: RepartitionCreateRequest): Observable<RepartitionAnalytique> {
    return this.http.post<ApiResponse<RepartitionAnalytique>>(`${API}/repartitions`, payload).pipe(map(r => r.data));
  }
  deleteRepartition(repartitionId: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/repartitions/${repartitionId}`).pipe(map(() => undefined));
  }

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
}
