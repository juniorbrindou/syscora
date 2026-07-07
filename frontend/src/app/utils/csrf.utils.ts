import { HttpRequest } from '@angular/common/http';

const CSRF_COOKIE = 'csrf_token';
const CSRF_HEADER = 'X-CSRF-Token';
const MUTATING_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

export function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export function withCsrfHeader<T>(req: HttpRequest<T>): HttpRequest<T> {
  if (!MUTATING_METHODS.has(req.method)) {
    return req;
  }
  const csrf = readCookie(CSRF_COOKIE);
  return csrf ? req.clone({ headers: req.headers.set(CSRF_HEADER, csrf) }) : req;
}
