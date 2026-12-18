import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, Balance, Resultat, Bilan, KPIs, RepartitionItem, RepartitionChargeItem, DerniereEcritureItem, EvolutionItem, MenuItem,
  PnlAnalytiqueResponse, BalanceAnalytiqueResponse, BudgetReelResponse, EvolutionNn1Response, ExportFormat
} from '../../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class RapportsApiService {
  private http = inject(HttpClient);

  private toParams(obj: Record<string, string | number | boolean | undefined>): HttpParams {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(obj)) {
      if (value !== undefined && value !== null && value !== '') params = params.set(key, value);
    }
    return params;
  }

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
    return this.http.get(`${API}/rapports/fec`, { params: new HttpParams().set('exercice', exercice), responseType: 'blob' });
  }
  getFecUrl(exercice: number): string {
    return `${API}/rapports/fec?exercice=${exercice}`;
  }

  getKPIs(): Observable<KPIs> {
    return this.http.get<ApiResponse<KPIs>>(`${API}/dashboard/kpis`).pipe(map(res => res.data));
  }
  getRepartitionCharges(annee?: number): Observable<RepartitionChargeItem[]> {
    return this.http.get<ApiResponse<RepartitionChargeItem[]>>(`${API}/dashboard/repartition-charges`, { params: this.toParams({ annee }) }).pipe(map(res => res.data));
  }
  getDernieresEcritures(limit = 8): Observable<DerniereEcritureItem[]> {
    return this.http.get<ApiResponse<DerniereEcritureItem[]>>(`${API}/dashboard/dernieres-ecritures`, { params: this.toParams({ limit }) }).pipe(map(res => res.data));
  }
  getRepartition(): Observable<RepartitionItem[]> {
    return this.http.get<ApiResponse<RepartitionItem[]>>(`${API}/dashboard/repartition`).pipe(map(res => res.data));
  }
  getEvolution(params: { granularite?: 'MOIS' | 'TRIMESTRE' | 'ANNEE'; annee?: number } = {}): Observable<EvolutionItem[]> {
    return this.http.get<ApiResponse<EvolutionItem[]>>(`${API}/dashboard/evolution`, { params: this.toParams(params) }).pipe(map(res => res.data));
  }
  getMenu(): Observable<MenuItem[]> {
    return this.http.get<ApiResponse<MenuItem[]>>(`${API}/menu`).pipe(map(res => res.data));
  }

  getPnlAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; groupe_par?: string; }): Observable<ApiResponse<PnlAnalytiqueResponse>> {
    return this.http.get<ApiResponse<PnlAnalytiqueResponse>>(`${API}/rapports/analytique/pnl`, { params: this.toParams(params) });
  }
  getBalanceAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; compte_type?: string; avec_solde_nul?: boolean; }): Observable<ApiResponse<BalanceAnalytiqueResponse>> {
    return this.http.get<ApiResponse<BalanceAnalytiqueResponse>>(`${API}/rapports/analytique/balance`, { params: this.toParams(params) });
  }
  getBudgetReelMultiPeriodes(params: { annee: number; budget_id?: number; axe_id?: number; granularite?: string; }): Observable<ApiResponse<BudgetReelResponse>> {
    return this.http.get<ApiResponse<BudgetReelResponse>>(`${API}/rapports/analytique/budget-reel`, { params: this.toParams(params) });
  }
  getEvolutionNvsN1(params: { annee: number; axe_id?: number; granularite?: string; }): Observable<ApiResponse<EvolutionNn1Response>> {
    return this.http.get<ApiResponse<EvolutionNn1Response>>(`${API}/rapports/analytique/evolution-n-n1`, { params: this.toParams(params) });
  }

  exportPnlAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; format?: ExportFormat; }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/pnl/export`, { params: this.toParams(params), responseType: 'blob' });
  }
  exportBalanceAnalytique(params: { date_debut: string; date_fin: string; axe_id?: number; format?: ExportFormat; }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/balance/export`, { params: this.toParams(params), responseType: 'blob' });
  }
  exportBudgetReel(params: { annee: number; budget_id?: number; axe_id?: number; granularite?: string; }): Observable<Blob> {
    return this.http.get(`${API}/rapports/analytique/budget-reel/export`, { params: this.toParams(params), responseType: 'blob' });
  }
  exportEcritures(params: { compte_id?: number; axe_id?: number; date_debut?: string; date_fin?: string; format?: ExportFormat; } = {}): Observable<Blob> {
    return this.http.get(`${API}/ecritures/export`, { params: this.toParams(params), responseType: 'blob' });
  }
  exportFactures(params: { type?: string; statut?: string; tiers_id?: number; format?: ExportFormat; } = {}): Observable<Blob> {
    return this.http.get(`${API}/factures/export`, { params: this.toParams(params), responseType: 'blob' });
  }
}
