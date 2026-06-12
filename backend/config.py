"""Configuration centralisée (sécurité, CORS, déploiement)."""
from __future__ import annotations

import os
import sys

from dotenv import load_dotenv

load_dotenv()

ENV = os.getenv("ENV", "development").lower()
IS_PRODUCTION = ENV == "production"
IS_DEVELOPMENT = ENV == "development"
EXPOSE_ERROR_DETAILS = os.getenv("EXPOSE_ERROR_DETAILS", "false").lower() == "true" or not IS_PRODUCTION

_WEAK_KEYS = frozenset({
    "syscora-super-secret-key-change-this-in-production-2024",
    "syscora-dev-secret-change-in-production",
    "changeme",
    "secret",
    "",
})


def validate_production_config() -> None:
    """Bloque le démarrage si la config prod contient des valeurs non sécurisées."""
    if not IS_PRODUCTION:
        return
    secret = os.getenv("SECRET_KEY", "")
    if not secret or secret in _WEAK_KEYS:
        print(
            "ERREUR CRITIQUE : SECRET_KEY non sécurisée en production.\n"
            "Générez une clé : python -c \"import secrets; print(secrets.token_urlsafe(64))\"",
            file=sys.stderr,
        )
        sys.exit(1)
    smtp_pass = os.getenv("SMTP_PASSWORD", "")
    if smtp_pass in ("CHANGE_ME", ""):
        print("AVERTISSEMENT : SMTP_PASSWORD non configuré en production.", file=sys.stderr)
    if os.getenv("EXPOSE_ERROR_DETAILS", "false").lower() == "true":
        print(
            "AVERTISSEMENT SÉCURITÉ : EXPOSE_ERROR_DETAILS=true en production expose les stack traces.",
            file=sys.stderr,
        )

_DEFAULT_CORS = "http://localhost:4200,http://127.0.0.1:4200,http://localhost:8085,http://localhost:8502,http://127.0.0.1:8502,http://[::1]:8502"
CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS).split(",")
    if origin.strip()
]
# Auto-inclure FRONTEND_URL dans les origines CORS autorisées
_frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
if _frontend_url and _frontend_url not in CORS_ORIGINS:
    CORS_ORIGINS.append(_frontend_url)

_DEFAULT_HOSTS = "localhost,127.0.0.1,api,syscora.brindoujunior.com"
ALLOWED_HOSTS: list[str] = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", _DEFAULT_HOSTS).split(",")
    if host.strip()
]

TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "false").lower() == "true"
