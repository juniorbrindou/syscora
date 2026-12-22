import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, PaginatedResponse, CompteBancaire, CompteBancaireCreateRequest, TransactionBancaire,
  ImportBancaireResult, RapprochementSuggestionsResponse, RapprochementAutoResponse
} from '../../models';

const API = '/api';

export interface ElementsARapprocher {
  transactions: { id: number; date: string; libelle: string; montant: string; sens: string }[];
  lignes: { id: number; date: string; libelle: string; debit: string; credit: string }[];
}

@Injectable({ providedIn: 'root' })
export class TresorerieApiService {
  private http = inject(HttpClient);

  getComptesBancaires(): Observable<CompteBancaire[]> {
    return this.http.get<ApiResponse<CompteBancaire[]>>(`${API}/comptes-bancaires`).pipe(map(r => r.data));
  }
  createCompteBancaire(payload: CompteBancaireCreateRequest): Observable<CompteBancaire> {
    return this.http.post<ApiResponse<CompteBancaire>>(`${API}/comptes-bancaires`, payload).pipe(map(r => r.data));
  }
  getTransactionsBancaires(compteId: number, skip = 0, limit = 50, isReconciled?: boolean): Observable<PaginatedResponse<TransactionBancaire>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (isReconciled !== undefined) params = params.set('is_reconciled', isReconciled);
    return this.http.get<PaginatedResponse<TransactionBancaire>>(`${API}/comptes-bancaires/${compteId}/transactions`, { params });
  }
  importReleveBancaire(compteId: number, format: 'csv' | 'ofx' | 'mt940', file: File): Observable<ApiResponse<ImportBancaireResult>> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<ApiResponse<ImportBancaireResult>>(`${API}/comptes-bancaires/${compteId}/import-${format}`, formData);
  }
  getElementsARapprocher(compteId: number): Observable<ElementsARapprocher> {
    return this.http.get<ApiResponse<ElementsARapprocher>>(`${API}/comptes-bancaires/${compteId}/rapprochement/a-rapprocher`).pipe(map(r => r.data));
  }
  getRapprochementSuggestions(compteId: number, body: { date_debut?: string; date_fin?: string; montant_tolerance?: number } = {}): Observable<RapprochementSuggestionsResponse> {
    return this.http.post<ApiResponse<RapprochementSuggestionsResponse>>(`${API}/comptes-bancaires/${compteId}/rapprochement/suggestions`, body).pipe(map(r => r.data));
  }
  runRapprochementAuto(compteId: number, body: { score_min?: number; dry_run?: boolean; montant_tolerance?: number } = {}): Observable<RapprochementAutoResponse> {
    return this.http.post<ApiResponse<RapprochementAutoResponse>>(`${API}/comptes-bancaires/${compteId}/rapprochement/auto`, body).pipe(map(r => r.data));
  }
  reconcilierTransaction(txId: number, ligneEcritureId: number, force = false): Observable<void> {
    let params = new HttpParams().set('ligne_ecriture_id', ligneEcritureId);
    if (force) params = params.set('force', true);
    return this.http.patch<ApiResponse<void>>(`${API}/transactions/${txId}/reconcilier`, null, { params }).pipe(map(() => undefined));
  }
}
