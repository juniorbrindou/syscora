import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, PaginatedResponse, Tiers, TiersCreateRequest, Facture, FactureCreateRequest,
  Paiement, PaiementCreateRequest, Avoir, AvoirCreate, FactureRetardInfo, RelanceClient,
  RelanceClientCreate, TemplatesRelanceResponse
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
}
