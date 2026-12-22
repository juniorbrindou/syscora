import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, PaginatedResponse, Tiers, TiersCreateRequest, Facture, FactureCreateRequest,
  Paiement, PaiementCreateRequest, Avoir, AvoirCreate, FactureRetardInfo, RelanceClient,
  RelanceClientCreate, TemplatesRelanceResponse,
  Article, ArticleCreateRequest, Devis, DevisCreateRequest,
  FactureRecurrente, FactureRecurrenteCreateRequest, FactureGenereeInfo,
  PieceJointe, EntitePieceJointe, FacturXVerification
} from '../../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class FacturationApiService {
  private http = inject(HttpClient);

  private toParams(obj: Record<string, string | number | boolean | undefined>): HttpParams {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(obj)) {
      if (value !== undefined && value !== null && value !== '') params = params.set(key, value);
    }
    return params;
  }

  getTiers(skip = 0, limit = 50, type?: string, search?: string, role?: 'CLIENT' | 'FOURNISSEUR'): Observable<PaginatedResponse<Tiers>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (role) params = params.set('role', role);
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

  getFactures(skip = 0, limit = 50, type?: string, statut?: string): Observable<PaginatedResponse<Facture>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (type) params = params.set('type', type);
    if (statut) params = params.set('statut', statut);
    return this.http.get<PaginatedResponse<Facture>>(`${API}/factures`, { params });
  }
  createFacture(payload: FactureCreateRequest): Observable<Facture> {
    return this.http.post<ApiResponse<Facture>>(`${API}/factures`, payload).pipe(map(r => r.data));
  }
  updateFacture(id: number, payload: FactureCreateRequest): Observable<Facture> {
    return this.http.put<ApiResponse<Facture>>(`${API}/factures/${id}`, payload).pipe(map(r => r.data));
  }
  deleteFacture(id: number): Observable<void> {
    return this.http.delete<ApiResponse<null>>(`${API}/factures/${id}`).pipe(map(() => undefined));
  }
  emettreFacture(id: number): Observable<Facture> {
    return this.http.patch<ApiResponse<Facture>>(`${API}/factures/${id}/emettre`, {}).pipe(map(r => r.data));
  }
  annulerFacture(id: number): Observable<void> {
    return this.http.patch<ApiResponse<void>>(`${API}/factures/${id}/annuler`, {}).pipe(map(() => undefined));
  }
  getSoldeFacture(factureId: number): Observable<{ total_ttc: string; reste_du: string }> {
    return this.http.get<ApiResponse<{ total_ttc: string; reste_du: string }>>(`${API}/factures/${factureId}/solde`).pipe(map(r => r.data));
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

  getAvoirs(params: { skip?: number; limit?: number; tiers_id?: number; statut?: string; date_debut?: string; date_fin?: string; } = {}): Observable<PaginatedResponse<Avoir>> {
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

  getFacturesEnRetard(joursRetard = 0): Observable<FactureRetardInfo[]> {
    const params = new HttpParams().set('jours_retard', joursRetard);
    return this.http.get<ApiResponse<FactureRetardInfo[]>>(`${API}/relances/factures-en-retard`, { params }).pipe(map(r => r.data));
  }
  envoyerRelance(data: RelanceClientCreate): Observable<RelanceClient> {
    return this.http.post<ApiResponse<RelanceClient>>(`${API}/relances`, data).pipe(map(r => r.data));
  }
  getRelances(params: { skip?: number; limit?: number; tiers_id?: number; facture_id?: number; statut?: string; niveau?: number; } = {}): Observable<PaginatedResponse<RelanceClient>> {
    return this.http.get<PaginatedResponse<RelanceClient>>(`${API}/relances`, { params: this.toParams(params) });
  }
  getTemplatesRelance(): Observable<TemplatesRelanceResponse> {
    return this.http.get<ApiResponse<TemplatesRelanceResponse>>(`${API}/relances/templates`).pipe(map(r => r.data));
  }
  getRelancesParTiers(tiersId: number): Observable<RelanceClient[]> {
    return this.http.get<ApiResponse<RelanceClient[]>>(`${API}/relances/tiers/${tiersId}`).pipe(map(r => r.data));
  }

  // ── Epic 7 — Articles ───────────────────────────────────────────────────────

  getArticles(params: { skip?: number; limit?: number; type?: string; actif?: boolean; search?: string } = {}): Observable<PaginatedResponse<Article>> {
    return this.http.get<PaginatedResponse<Article>>(`${API}/articles`, { params: this.toParams(params) });
  }
  getArticle(id: number): Observable<Article> {
    return this.http.get<ApiResponse<Article>>(`${API}/articles/${id}`).pipe(map(r => r.data));
  }
  createArticle(payload: ArticleCreateRequest): Observable<Article> {
    return this.http.post<ApiResponse<Article>>(`${API}/articles`, payload).pipe(map(r => r.data));
  }
  updateArticle(id: number, payload: Partial<ArticleCreateRequest & { is_active: boolean }>): Observable<Article> {
    return this.http.put<ApiResponse<Article>>(`${API}/articles/${id}`, payload).pipe(map(r => r.data));
  }
  deleteArticle(id: number): Observable<string | undefined> {
    return this.http.delete<ApiResponse<void>>(`${API}/articles/${id}`).pipe(map(r => r.message));
  }

  // ── Epic 7 — Devis ──────────────────────────────────────────────────────────

  getDevisList(params: { skip?: number; limit?: number; statut?: string; tiers_id?: number; search?: string } = {}): Observable<PaginatedResponse<Devis>> {
    return this.http.get<PaginatedResponse<Devis>>(`${API}/devis`, { params: this.toParams(params) });
  }
  getDevis(id: number): Observable<Devis> {
    return this.http.get<ApiResponse<Devis>>(`${API}/devis/${id}`).pipe(map(r => r.data));
  }
  createDevis(payload: DevisCreateRequest): Observable<Devis> {
    return this.http.post<ApiResponse<Devis>>(`${API}/devis`, payload).pipe(map(r => r.data));
  }
  updateDevis(id: number, payload: Partial<DevisCreateRequest>): Observable<Devis> {
    return this.http.put<ApiResponse<Devis>>(`${API}/devis/${id}`, payload).pipe(map(r => r.data));
  }
  deleteDevis(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/devis/${id}`).pipe(map(() => undefined));
  }
  envoyerDevis(id: number): Observable<Devis> {
    return this.http.post<ApiResponse<Devis>>(`${API}/devis/${id}/envoyer`, {}).pipe(map(r => r.data));
  }
  accepterDevis(id: number): Observable<Devis> {
    return this.http.post<ApiResponse<Devis>>(`${API}/devis/${id}/accepter`, {}).pipe(map(r => r.data));
  }
  refuserDevis(id: number): Observable<Devis> {
    return this.http.post<ApiResponse<Devis>>(`${API}/devis/${id}/refuser`, {}).pipe(map(r => r.data));
  }
  convertirDevis(id: number): Observable<Facture> {
    return this.http.post<ApiResponse<Facture>>(`${API}/devis/${id}/convertir`, {}).pipe(map(r => r.data));
  }
  downloadDevisPdf(id: number): Observable<Blob> {
    return this.http.get(`${API}/devis/${id}/pdf`, { responseType: 'blob' });
  }

  // ── Epic 7 — Factures récurrentes ───────────────────────────────────────────

  getFacturesRecurrentes(params: { skip?: number; limit?: number; actif?: boolean; tiers_id?: number } = {}): Observable<PaginatedResponse<FactureRecurrente>> {
    return this.http.get<PaginatedResponse<FactureRecurrente>>(`${API}/factures-recurrentes`, { params: this.toParams(params) });
  }
  getFactureRecurrente(id: number): Observable<FactureRecurrente> {
    return this.http.get<ApiResponse<FactureRecurrente>>(`${API}/factures-recurrentes/${id}`).pipe(map(r => r.data));
  }
  createFactureRecurrente(payload: FactureRecurrenteCreateRequest): Observable<FactureRecurrente> {
    return this.http.post<ApiResponse<FactureRecurrente>>(`${API}/factures-recurrentes`, payload).pipe(map(r => r.data));
  }
  updateFactureRecurrente(id: number, payload: Partial<FactureRecurrenteCreateRequest>): Observable<FactureRecurrente> {
    return this.http.put<ApiResponse<FactureRecurrente>>(`${API}/factures-recurrentes/${id}`, payload).pipe(map(r => r.data));
  }
  toggleFactureRecurrente(id: number): Observable<FactureRecurrente> {
    return this.http.post<ApiResponse<FactureRecurrente>>(`${API}/factures-recurrentes/${id}/toggle`, {}).pipe(map(r => r.data));
  }
  deleteFactureRecurrente(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/factures-recurrentes/${id}`).pipe(map(() => undefined));
  }
  genererFactureRecurrente(id: number): Observable<FactureGenereeInfo> {
    return this.http.post<ApiResponse<FactureGenereeInfo>>(`${API}/factures-recurrentes/${id}/generer`, {}).pipe(map(r => r.data));
  }

  // ── Epic 7 — Pièces jointes ─────────────────────────────────────────────────

  getPiecesJointes(entiteType: EntitePieceJointe, entiteId: number): Observable<PieceJointe[]> {
    return this.http.get<ApiResponse<PieceJointe[]>>(`${API}/pieces-jointes/${entiteType}/${entiteId}`).pipe(map(r => r.data));
  }
  uploadPieceJointe(entiteType: EntitePieceJointe, entiteId: number, file: File): Observable<PieceJointe> {
    const form = new FormData();
    form.append('file', file, file.name);
    return this.http.post<ApiResponse<PieceJointe>>(`${API}/pieces-jointes/${entiteType}/${entiteId}`, form).pipe(map(r => r.data));
  }
  downloadPieceJointe(id: number): Observable<Blob> {
    return this.http.get(`${API}/pieces-jointes/${id}/download`, { responseType: 'blob' });
  }
  deletePieceJointe(id: number): Observable<void> {
    return this.http.delete<ApiResponse<void>>(`${API}/pieces-jointes/${id}`).pipe(map(() => undefined));
  }

  // ── Epic 7 — Factur-X ───────────────────────────────────────────────────────

  verifierFacturX(factureId: number): Observable<FacturXVerification> {
    return this.http.get<ApiResponse<FacturXVerification>>(`${API}/factures/${factureId}/facturx/verifier`).pipe(map(r => r.data));
  }
  downloadFacturX(factureId: number): Observable<Blob> {
    return this.http.get(`${API}/factures/${factureId}/facturx`, { responseType: 'blob' });
  }
}
