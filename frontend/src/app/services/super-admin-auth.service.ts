import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, of } from 'rxjs';
import { catchError, map, tap } from 'rxjs/operators';

interface SuperAdminSession {
  email: string;
  role: 'superadmin';
}

interface ApiResponse<T> {
  success?: boolean;
  data: T;
  message?: string;
}

@Injectable({ providedIn: 'root' })
export class SuperAdminAuthService {
  private http = inject(HttpClient);
  private router = inject(Router);
  private _session = signal<SuperAdminSession | null>(null);

  readonly session = this._session.asReadonly();

  login(email: string, password: string): Observable<SuperAdminSession> {
    return this.http
      .post<ApiResponse<SuperAdminSession>>('/api/superadmin/login', { email, password })
      .pipe(
        map((res) => res.data),
        tap((data) => this._session.set(data)),
      );
  }

  checkSession(): Observable<SuperAdminSession | null> {
    return this.http.get<ApiResponse<SuperAdminSession>>('/api/superadmin/me').pipe(
      map((res) => res.data ?? null),
      tap((data) => this._session.set(data)),
      catchError(() => {
        this._session.set(null);
        return of(null);
      }),
    );
  }

  logout(): void {
    this.http.post('/api/superadmin/logout', {}).subscribe({
      next: () => {},
      error: () => {},
    });
    this._session.set(null);
    this.router.navigate(['/superadmin/login']);
  }

  isAuthenticated(): boolean {
    return this._session() !== null;
  }
}
