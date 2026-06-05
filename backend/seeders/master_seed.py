"""Seed initial de la base MASTER : super-admin + tenant par défaut."""
from __future__ import annotations

import logging
import os
import secrets

from sqlalchemy.orm import Session

from master_models import SuperAdmin, Tenant, TenantPlan, TenantStatus, UserTenantMap

logger = logging.getLogger("syscora.seed.master")


def seed_superadmin(db: Session) -> None:
    """Crée le super-admin initial si aucun n'existe."""
    if db.query(SuperAdmin).first():
        return

    from auth import hash_password

    email = os.getenv("SUPERADMIN_EMAIL", "superadmin@syscora.local")
    password = os.getenv("SUPERADMIN_INITIAL_PASSWORD")

    if not password:
        from config import IS_PRODUCTION
        if IS_PRODUCTION:
            raise RuntimeError(
                "SUPERADMIN_INITIAL_PASSWORD doit être défini en production."
            )
        password = secrets.token_urlsafe(16)
        logger.warning(
            "Mot de passe super-admin initial généré pour %s : %s — conservez-le précieusement.",
            email,
            password,
        )

    db.add(SuperAdmin(email=email, hashed_password=hash_password(password)))
    db.commit()
    logger.info("Super-admin créé : %s", email)


def seed_default_tenant(
    db: Session,
    *,
    existing_db_url: str,
    files_root: str,
) -> Tenant | None:
    """Crée l'entrée Tenant 'default' si aucun tenant n'existe (migration v2→v3)."""
    if db.query(Tenant).first():
        return None

    import os as _os
    files_path = _os.path.join(files_root, "default")

    tenant = Tenant(
        slug="default",
        name="Société par défaut",
        status=TenantStatus.ACTIVE,
        plan=TenantPlan.PCG,
        db_url=existing_db_url,
        files_path=files_path,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    logger.info("Tenant 'default' enregistré (migration v2→v3).")
    return tenant


def register_user_tenant(db: Session, email: str, tenant_slug: str) -> None:
    """Ajoute un mapping email ↔ tenant dans UserTenantMap (idempotent)."""
    exists = (
        db.query(UserTenantMap)
        .filter(UserTenantMap.email == email, UserTenantMap.tenant_slug == tenant_slug)
        .first()
    )
    if not exists:
        db.add(UserTenantMap(email=email, tenant_slug=tenant_slug))
        db.commit()
