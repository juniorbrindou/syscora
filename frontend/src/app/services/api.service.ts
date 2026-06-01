import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';

import {
  ApiResponse,
  AxeAnalytique,
  AxeCreateRequest,
  CompteAnalytique,
  CompteCreateRequest,
  EcritureAnalytique,
  EcritureCreateRequest,
  EvolutionItem,
  KPIs,
  PaginatedResponse,
  RepartitionItem,
  Token,
  MenuItem,
  User,
} from '../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  // ── Auth ──────────────────────────────────────────────────────────────────

  login(email: string, password: string): Observable<Token> {
    return this.http.post<ApiResponse<Token>>(`${API}/auth/login`, { email, password }).pipe(
      map(res => res.data)
    );
  }

  // ── Comptes analytiques ───────────────────────────────────────────────────

  getComptes(): Observable<CompteAnalytique[]> {
    return this.http.get<PaginatedResponse<CompteAnalytique>>(`${API}/comptes`).pipe(
      map(res => res.data)
    );
  }

  createCompte(payload: CompteCreateRequest): Observable<CompteAnalytique> {
    return this.http.post<ApiResponse<CompteAnalytique>>(`${API}/comptes`, payload).pipe(
      map(res => res.data)
    );
  }

  updateCompte(id: number, payload: Partial<CompteCreateRequest & { is_active: boolean }>): Observable<CompteAnalytique> {
    return this.http.put<ApiResponse<CompteAnalytique>>(`${API}/comptes/${id}`, payload).pipe(
      map(res => res.data)
    );
  }

  deleteCompte(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/comptes/${id}`);
  }

  // ── Axes analytiques ──────────────────────────────────────────────────────

  getAxes(): Observable<AxeAnalytique[]> {
    return this.http.get<PaginatedResponse<AxeAnalytique>>(`${API}/axes`).pipe(
      map(res => res.data)
    );
  }

  createAxe(payload: AxeCreateRequest): Observable<AxeAnalytique> {
    return this.http.post<ApiResponse<AxeAnalytique>>(`${API}/axes`, payload).pipe(
      map(res => res.data)
    );
  }

  updateAxe(id: number, payload: Partial<AxeCreateRequest & { is_active: boolean }>): Observable<AxeAnalytique> {
    return this.http.put<ApiResponse<AxeAnalytique>>(`${API}/axes/${id}`, payload).pipe(
      map(res => res.data)
    );
  }

  deleteAxe(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/axes/${id}`);
  }

  // ── Écritures analytiques ─────────────────────────────────────────────────

  getEcritures(skip = 0, limit = 50, compteId?: number, axeId?: number): Observable<EcritureAnalytique[]> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (compteId != null) params = params.set('compte_id', compteId);
    if (axeId != null) params = params.set('axe_id', axeId);
    return this.http.get<PaginatedResponse<EcritureAnalytique>>(`${API}/ecritures`, { params }).pipe(
      map(res => res.data)
    );
  }

  createEcriture(payload: EcritureCreateRequest): Observable<EcritureAnalytique> {
    return this.http.post<ApiResponse<EcritureAnalytique>>(`${API}/ecritures`, payload).pipe(
      map(res => res.data)
    );
  }

  // ── Dashboard ─────────────────────────────────────────────────────────────

  getKPIs(): Observable<KPIs> {
    return this.http.get<ApiResponse<KPIs>>(`${API}/dashboard/kpis`).pipe(
      map(res => res.data)
    );
  }

  getRepartition(): Observable<RepartitionItem[]> {
    return this.http.get<ApiResponse<RepartitionItem[]>>(`${API}/dashboard/repartition`).pipe(
      map(res => res.data)
    );
  }

  getEvolution(): Observable<EvolutionItem[]> {
    return this.http.get<ApiResponse<EvolutionItem[]>>(`${API}/dashboard/evolution`).pipe(
      map(res => res.data)
    );
  }

  getMenu(): Observable<MenuItem[]> {
    return this.http.get<ApiResponse<MenuItem[]>>(`${API}/menu`).pipe(
      map(res => res.data)
    );
  }

  // ── Administration des Utilisateurs ───────────────────────────────────────────

  getUsers(skip = 0, limit = 50): Observable<PaginatedResponse<User>> {
    const params = new HttpParams().set('skip', skip).set('limit', limit);
    return this.http.get<PaginatedResponse<User>>(`${API}/users`, { params });
  }

  createUser(payload: any): Observable<User> {
    return this.http.post<ApiResponse<User>>(`${API}/users`, payload).pipe(
      map(res => res.data)
    );
  }

  updateUser(id: number, payload: any): Observable<User> {
    return this.http.put<ApiResponse<User>>(`${API}/users/${id}`, payload).pipe(
      map(res => res.data)
    );
  }

  resetUserPassword(id: number, payload: any): Observable<void> {
    return this.http.put<ApiResponse<void>>(`${API}/users/${id}/password`, payload).pipe(
      map(() => undefined)
    );
  }
}
