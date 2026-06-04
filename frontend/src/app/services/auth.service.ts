import { Injectable, signal, inject } from '@angular/core';
import { Router } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { Observable, of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { Token, User, ApiResponse } from '../models';

const USER_KEY = 'syscora_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private _user = signal<User | null>(this._loadUser());

  readonly user = this._user.asReadonly();

  constructor(private router: Router) {}

  private _loadUser(): User | null {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  saveSession(token: Token): void {
    localStorage.setItem(USER_KEY, JSON.stringify(token.user));
    this._user.set(token.user);
  }

  updateUser(user: User): void {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    this._user.set(user);
  }

  logout(): void {
    // Fire-and-forget backend request to blacklist the active token
    // The browser will automatically attach the HttpOnly cookie.
    this.http.post('/api/auth/logout', {}).subscribe({
      next: () => {},
      error: () => {}
    });

    localStorage.removeItem(USER_KEY);
    this._user.set(null);
    this.router.navigate(['/login']);
  }

  checkSession(): Observable<User | null> {
    return this.http.get<ApiResponse<User>>('/api/auth/me').pipe(
      map((res: any) => {
        localStorage.setItem(USER_KEY, JSON.stringify(res.data));
        this._user.set(res.data);
        return res.data;
      }),
      catchError(() => {
        localStorage.removeItem(USER_KEY);
        this._user.set(null);
        return of(null);
      })
    );
  }

  isAuthenticated(): boolean {
    return this.user() !== null;
  }
}
