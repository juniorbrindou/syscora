"""Protection CSRF double-submit cookie pour l'auth par cookies HttpOnly."""
from __future__ import annotations

import secrets
from typing import Iterable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

import schemas
from auth import REFRESH_TOKEN_EXPIRE_DAYS, ENV
from config import CORS_ORIGINS

CSRF_COOKIE = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"

CSRF_EXEMPT_PATHS: frozenset[str] = frozenset({
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/forgot-password",
    "/api/auth/reset-password",
    "/api/auth/verify-email",
    "/api/auth/resend-verification",
    "/health",
    "/",
})

MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def set_csrf_cookie(response: Response, token: str | None = None) -> str:
    """Pose le cookie CSRF lisible par JS (double-submit). SameSite=Lax documenté."""
    value = token or secrets.token_urlsafe(32)
    response.set_cookie(
        key=CSRF_COOKIE,
        value=value,
        httponly=False,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax",
        secure=ENV == "production",
    )
    return value


def clear_csrf_cookie(response: Response) -> None:
    response.delete_cookie(CSRF_COOKIE)


def _origin_allowed(origin: str | None, allowed: Iterable[str]) -> bool:
    if not origin:
        return True
    return origin.rstrip("/") in {o.rstrip("/") for o in allowed}


def _csrf_error(request: Request, message: str) -> JSONResponse:
    trace_id = getattr(request.state, "trace_id", None)
    body = schemas.ErrorResponse(
        message=message,
        error=schemas.ErrorDetail(code="CSRF_VALIDATION_FAILED"),
        trace_id=trace_id,
    )
    return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content=body.model_dump())


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method not in MUTATING_METHODS:
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        if path in CSRF_EXEMPT_PATHS:
            return await call_next(request)

        has_access_cookie = "access_token" in request.cookies
        auth_header = request.headers.get("authorization", "")
        has_bearer = auth_header.lower().startswith("bearer ")

        if has_access_cookie and not has_bearer:
            cookie_csrf = request.cookies.get(CSRF_COOKIE)
            header_csrf = request.headers.get(CSRF_HEADER)
            if not cookie_csrf or not header_csrf or cookie_csrf != header_csrf:
                return _csrf_error(request, "Jeton CSRF manquant ou invalide.")

            origin = request.headers.get("origin")
            if not _origin_allowed(origin, CORS_ORIGINS):
                return _csrf_error(request, f"Origine de la requête non autorisée: {origin}")

        return await call_next(request)
