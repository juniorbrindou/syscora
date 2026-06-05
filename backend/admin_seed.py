"""Création sécurisée du compte administrateur initial."""
from __future__ import annotations

import logging
import os
import secrets

from config import IS_PRODUCTION

logger = logging.getLogger("syscora.seed")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@syscora.com")
ADMIN_FULL_NAME = os.getenv("ADMIN_FULL_NAME", "Administrateur Syscora")


def resolve_admin_initial_password() -> str:
    """Mot de passe admin : obligatoire en prod, aléatoire loggé une fois en dev."""
    explicit = os.getenv("ADMIN_INITIAL_PASSWORD")
    if explicit:
        return explicit
    if IS_PRODUCTION:
        raise RuntimeError(
            "ADMIN_INITIAL_PASSWORD must be set in production when seeding the first admin user."
        )
    generated = secrets.token_urlsafe(16)
    logger.warning(
        "Mot de passe admin initial généré pour %s : %s — changez-le immédiatement.",
        ADMIN_EMAIL,
        generated,
    )
    return generated
