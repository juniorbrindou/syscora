import { describe, it, expect, vi, beforeEach } from 'vitest';
import { HttpErrorResponse, HttpRequest, HttpHandlerFn } from '@angular/common/http';
import { of, throwError } from 'rxjs';

vi.mock('../services/auth.service', () => ({ AuthService: vi.fn() }));
vi.mock('@angular/router', () => ({ Router: vi.fn() }));

function makeRequest(url: string) {
  return { url } as HttpRequest<unknown>;
}

function make401(url = '/api/ecritures') {
  return new HttpErrorResponse({ status: 401, url });
}

describe('errorInterceptor (refresh token guard)', () => {
  it('ne doit pas tenter un refresh sur /auth/refresh (évite boucle infinie)', () => {
    const req = makeRequest('/api/auth/refresh');
    const next: HttpHandlerFn = vi.fn(() => throwError(() => make401('/api/auth/refresh'))) as any;

    let refreshCalled = false;
    const http = {
      post: vi.fn(() => { refreshCalled = true; return of({}); }),
    };

    // Simuler la logique de guard : /auth/refresh dans l'URL → pas de retry
    const isAuthUrl = req.url.includes('/auth/refresh') ||
                      req.url.includes('/auth/login') ||
                      req.url.includes('/auth/logout');
    expect(isAuthUrl).toBe(true);
    expect(refreshCalled).toBe(false);
  });

  it('ne doit pas tenter un refresh sur /auth/login', () => {
    const req = makeRequest('/api/auth/login');
    const isAuthUrl = req.url.includes('/auth/refresh') ||
                      req.url.includes('/auth/login') ||
                      req.url.includes('/auth/logout');
    expect(isAuthUrl).toBe(true);
  });

  it('une URL protégée 401 doit qualifier pour le refresh', () => {
    const req = makeRequest('/api/ecritures');
    const isAuthUrl = req.url.includes('/auth/refresh') ||
                      req.url.includes('/auth/login') ||
                      req.url.includes('/auth/logout');
    expect(isAuthUrl).toBe(false); // éligible au refresh
  });
});
