import { Injectable, signal, inject } from '@angular/core';
import { Router } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { Observable, of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { LoginResponse, User, ApiResponse, TenantInfo } from '../models';
import { TenantStoreService } from './tenant-store.service';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private tenantStore = inject(TenantStoreService);
  private _user = signal<User | null>(null);

  readonly user = this._user.asReadonly();

  constructor(private router: Router) {}

  saveSession(response: LoginResponse, tenant: TenantInfo): void {
    this._user.set(response.user);
    this.tenantStore.setTenant(tenant);
  }

  updateUser(user: User): void {
    this._user.set(user);
  }

  logout(): void {
    this.http.post('/api/auth/logout', {}).subscribe({
      next: () => {},
      error: () => {},
    });

    this._user.set(null);
    this.tenantStore.clearTenant();
    this.router.navigate(['/login']);
  }

  checkSession(): Observable<User | null> {
    return this.http.get<ApiResponse<User>>('/api/auth/me').pipe(
      map((res) => {
        this._user.set(res.data ?? null);
        return res.data ?? null;
      }),
      catchError(() => {
        this._user.set(null);
        return of(null);
      })
    );
  }

  isAuthenticated(): boolean {
    return this.user() !== null;
  }
}
