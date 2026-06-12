import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import {
  ApiResponse, PaginatedResponse, Budget, BudgetCreateRequest, BudgetVsReel, RevisionBudget, RevisionBudgetCreateRequest
} from '../../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class BudgetApiService {
  private http = inject(HttpClient);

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
}
