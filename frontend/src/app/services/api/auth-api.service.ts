import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { User, AuditLog, TenantInfo, PaginatedResponse, ApiResponse } from '../../models';

const API = '/api';

@Injectable({ providedIn: 'root' })
export class AuthApiService {
  private http = inject(HttpClient);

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
    return this.http.post<ApiResponse<void>>(`${API}/auth/forgot-password`, { email }).pipe(map(() => undefined));
  }

  resetPassword(payload: any): Observable<void> {
    return this.http.post<ApiResponse<void>>(`${API}/auth/reset-password`, payload).pipe(map(() => undefined));
  }

  verifyEmail(token: string, newPassword?: string): Observable<void> {
    const body: { token: string; new_password?: string } = { token };
    if (newPassword) body.new_password = newPassword;
    return this.http.post<ApiResponse<void>>(`${API}/auth/verify-email`, body).pipe(map(() => undefined));
  }

  resendVerification(email: string): Observable<void> {
    return this.http.post<ApiResponse<void>>(`${API}/auth/resend-verification`, { email }).pipe(map(() => undefined));
  }

  getMe(): Observable<User> {
    return this.http.get<ApiResponse<User>>(`${API}/auth/me`).pipe(map(r => r.data));
  }

  getSuperadminTenants(): Observable<any> {
    return this.http.get<any>(`${API}/superadmin/tenants`);
  }

  getSuperadminTenant(slug: string): Observable<any> {
    return this.http.get<any>(`${API}/superadmin/tenants/${slug}`);
  }

  createSuperadminTenant(payload: any): Observable<any> {
    return this.http.post<any>(`${API}/superadmin/tenants`, payload);
  }

  suspendTenant(slug: string): Observable<any> {
    return this.http.put<any>(`${API}/superadmin/tenants/${slug}/suspend`, {});
  }

  activateTenant(slug: string): Observable<any> {
    return this.http.put<any>(`${API}/superadmin/tenants/${slug}/activate`, {});
  }

  updateMe(payload: { full_name?: string; email?: string }): Observable<User> {
    return this.http.put<ApiResponse<User>>(`${API}/me`, payload).pipe(map(r => r.data));
  }

  changePassword(current_password: string, new_password: string): Observable<void> {
    return this.http.put<ApiResponse<void>>(`${API}/me/password`, { current_password, new_password }).pipe(map(() => undefined));
  }
}
