import { HttpErrorResponse, HttpInterceptorFn, HttpClient } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { BehaviorSubject, catchError, filter, switchMap, take, throwError } from 'rxjs';
import { AuthService } from '../services/auth.service';
import { cleanApiError } from '../utils/error.utils';
import { withCsrfHeader } from '../utils/csrf.utils';

// Queue to hold requests while refreshing the token
let isRefreshing = false;
const refreshTokenSubject = new BehaviorSubject<boolean | null>(null);

const surRouteSuperAdmin = (): boolean => window.location.pathname.startsWith('/superadmin');
/** Pages accessibles sans session : l'échec du contrôle de session ne doit pas y renvoyer vers /login. */
const surRoutePublique = (): boolean => ['/forgot-password', '/reset-password', '/verify-email'].includes(window.location.pathname);

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);
  const auth = inject(AuthService);
  const deconnecter = (): void => { if (!surRouteSuperAdmin() && !surRoutePublique()) auth.logout(); };
  const http = inject(HttpClient);

  return next(req).pipe(
    catchError((err: HttpErrorResponse) => {
      // Map new standardized error envelope's human readable message to old 'detail' format
      // for seamless backward compatibility across all frontend components.
      if (err.error && typeof err.error === 'object') {
        const body = err.error as any;
        // Normalise vers .detail pour la compatibilité ascendante
        if (body.message && !body.detail) {
          body.detail = body.message;
        }
        // Nettoie les messages de validation technique (Pydantic / FastAPI)
        // pour ne laisser que la partie lisible par un utilisateur non-technique.
        if (body.message) {
          body.message = cleanApiError(body.message, body.message);
        }
        if (body.detail && typeof body.detail === 'string') {
          body.detail = cleanApiError(body.detail, body.detail);
        }
      }

      // Check for 401 Unauthorized to trigger silent refresh, ignoring auth routes
      if (
        err.status === 401 &&
        !req.url.includes('/auth/login') &&
        !req.url.includes('/auth/refresh') &&
        !req.url.includes('/auth/logout') &&
        !req.url.includes('/superadmin/')
      ) {
        if (!isRefreshing) {
          isRefreshing = true;
          refreshTokenSubject.next(null);

          // Request new tokens in the background (using cookies automatically)
          return http.post<any>('/api/auth/refresh', {}, { withCredentials: true }).pipe(
            switchMap(() => {
              isRefreshing = false;
              refreshTokenSubject.next(true);
              // Retry the original request with the new rotated cookies + fresh CSRF token
              return next(withCsrfHeader(req));
            }),
            catchError((refreshErr) => {
              isRefreshing = false;
              refreshTokenSubject.next(false);
              console.warn('[auth] Refresh token invalide ou expiré — déconnexion forcée');
              deconnecter();
              return throwError(() => refreshErr);
            })
          );
        } else {
          // If a refresh is already in progress, wait for it to complete
          return refreshTokenSubject.pipe(
            filter((result) => result !== null),
            take(1),
            switchMap((success) => {
              if (success) {
                // Retry the request after successful refresh, with fresh CSRF token
                return next(withCsrfHeader(req));
              } else {
                // Logout if refresh failed
                deconnecter();
                return throwError(() => err);
              }
            })
          );
        }
      }

      // Bulletproof safety net: If any 401 unhandled error reaches here (excluding login/logout attempts),
      // we must instantly clear local session to stay in sync with the backend.
      if (err.status === 401 && !req.url.includes('/auth/login') && !req.url.includes('/auth/logout')) {
        deconnecter();
      }

      return throwError(() => err);
    })
  );
};
