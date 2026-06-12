"""Middleware de résolution du tenant depuis le JWT."""
from __future__ import annotations

import logging
import os

from fastapi import status
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("syscora.tenant")

# Routes qui ne nécessitent pas de contexte tenant
_BYPASS_PREFIXES = (
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/forgot-password",
    "/api/auth/reset-password",
    "/api/auth/verify-email",
    "/api/auth/resend-verification",
    "/api/superadmin",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/",
)


def _extract_tenant_slug(token: str) -> str | None:
    """Décode le JWT sans vérifier l'expiration pour extraire le tenant."""
    try:
        secret = os.getenv("SECRET_KEY") or "syscora-super-secret-key-change-this-in-production-2024"
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"verify_exp": False},
        )
        return payload.get("tenant")
    except JWTError:
        return None


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Extrait le tenant_slug depuis le JWT (cookie ou Bearer) et le stocke
    dans request.state.tenant_slug pour que get_db() puisse l'utiliser.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # Routes publiques : pas de contexte tenant
        if any(path.startswith(prefix) for prefix in _BYPASS_PREFIXES):
            request.state.tenant_slug = None
            return await call_next(request)

        # Extraction du token
        token: str | None = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
        if not token:
            token = request.cookies.get("access_token")

        # Résolution du tenant
        tenant_slug: str | None = None
        if token:
            tenant_slug = _extract_tenant_slug(token)

        # Vérification du statut tenant (seulement si slug présent)
        if tenant_slug:
            from master_database import MasterSessionLocal
            import master_models as mm

            master_db = MasterSessionLocal()
            try:
                tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == tenant_slug).first()
                if tenant is None:
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={"success": False, "message": "Tenant introuvable"},
                    )
                if tenant.status == mm.TenantStatus.SUSPENDED:
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={"success": False, "message": "Accès suspendu. Contactez votre administrateur."},
                    )
                if tenant.status == mm.TenantStatus.ARCHIVED:
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={"success": False, "message": "Ce compte a été archivé."},
                    )
            finally:
                master_db.close()

        request.state.tenant_slug = tenant_slug
        logger.debug("Tenant résolu : %s pour %s %s", tenant_slug, request.method, path)
        return await call_next(request)
