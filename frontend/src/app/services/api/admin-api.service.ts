import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { User, AuditLog, ParametresSociete, ParametresSocieteUpdate, PaginatedResponse, ApiResponse } from '../../models';

const API = '/api';

export type LogoVariant = 'logo' | 'logo-icon' | 'favicon';

@Injectable({ providedIn: 'root' })
export class AdminApiService {
  private http = inject(HttpClient);

  getAuditLogs(skip = 0, limit = 50, resourceType?: string): Observable<PaginatedResponse<AuditLog>> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (resourceType) params = params.set('resource_type', resourceType);
    return this.http.get<PaginatedResponse<AuditLog>>(`${API}/audit-logs`, { params });
  }

  getParametresSociete(): Observable<ParametresSociete> {
    return this.http.get<ApiResponse<ParametresSociete>>(`${API}/parametres-societe`).pipe(map(r => r.data));
  }

  updateParametresSociete(payload: ParametresSocieteUpdate): Observable<ParametresSociete> {
    return this.http.put<ApiResponse<ParametresSociete>>(`${API}/parametres-societe`, payload).pipe(map(r => r.data));
  }

  uploadLogoSociete(file: File, variant: LogoVariant = 'logo'): Observable<ParametresSociete> {
    const fd = new FormData();
    fd.append('file', file);
    return this.http.post<ApiResponse<ParametresSociete>>(`${API}/parametres-societe/${variant}`, fd).pipe(map(r => r.data));
  }

  deleteLogoSociete(variant: LogoVariant = 'logo'): Observable<ParametresSociete> {
    return this.http.delete<ApiResponse<ParametresSociete>>(`${API}/parametres-societe/${variant}`).pipe(map(r => r.data));
  }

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
}
