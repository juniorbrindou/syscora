import { HttpInterceptorFn } from '@angular/common/http';

const MUTATING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  let headers = req.headers;
  if (MUTATING.has(req.method)) {
    const csrf = readCookie('csrf_token');
    if (csrf) {
      headers = req.headers.set('X-CSRF-Token', csrf);
    }
  }
  return next(req.clone({ withCredentials: true, headers }));
};
