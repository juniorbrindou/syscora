"""Registre des tenants : résolution slug → engine SQLAlchemy (cache in-memory)."""
from __future__ import annotations

import logging
import os
import re
import secrets
from threading import Lock
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

import master_models as mm

logger = logging.getLogger("syscora.tenant_registry")

_POOL_SIZE = int(os.getenv("TENANT_DB_POOL_SIZE", "5"))
_MAX_OVERFLOW = int(os.getenv("TENANT_DB_MAX_OVERFLOW", "10"))


def _slug_to_db_name(slug: str) -> str:
    """Convertit un slug tenant en nom de base PostgreSQL."""
    safe = re.sub(r"[^a-z0-9]", "_", slug.lower())
    return f"syscora_{safe}"


def _build_tenant_db_url(slug: str) -> str:
    """Construit l'URL de connexion pour la DB tenant depuis la DB master."""
    from master_database import MASTER_DATABASE_URL
    db_name = _slug_to_db_name(slug)
    return re.sub(r"/[^/]*$", f"/{db_name}", MASTER_DATABASE_URL)


class TenantRegistry:
    """Singleton gérant le pool d'engines SQLAlchemy par tenant."""

    _instance: Optional["TenantRegistry"] = None
    _lock: Lock = Lock()

    def __init__(self):
        self._engines: dict[str, Engine] = {}
        self._cache_lock = Lock()

    @classmethod
    def get_instance(cls) -> "TenantRegistry":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ── résolution ────────────────────────────────────────────────────────────

    def get_tenant(self, slug: str, master_db: Session) -> mm.Tenant:
        """Charge le tenant depuis la master DB (lève 404 / 403 si invalide)."""
        from fastapi import HTTPException, status

        tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
        if tenant is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tenant '{slug}' introuvable",
            )
        if tenant.status == mm.TenantStatus.SUSPENDED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès suspendu. Contactez votre administrateur.",
            )
        if tenant.status == mm.TenantStatus.ARCHIVED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Ce compte a été archivé.",
            )
        return tenant

    def get_engine(self, slug: str) -> Engine:
        """Retourne l'engine SQLAlchemy du tenant (créé et mis en cache si absent)."""
        with self._cache_lock:
            if slug not in self._engines:
                from master_database import MasterSessionLocal
                master_db = MasterSessionLocal()
                try:
                    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
                    if tenant is None:
                        raise ValueError(f"Tenant '{slug}' introuvable dans la master DB")
                    db_url = tenant.db_url
                finally:
                    master_db.close()

                engine = create_engine(
                    db_url,
                    pool_pre_ping=True,
                    pool_size=_POOL_SIZE,
                    max_overflow=_MAX_OVERFLOW,
                )
                self._engines[slug] = engine
                logger.debug("Engine créé pour tenant '%s'", slug)
            return self._engines[slug]

    def get_session_factory(self, slug: str) -> sessionmaker:
        engine = self.get_engine(slug)
        return sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def invalidate(self, slug: str) -> None:
        """Supprime l'engine mis en cache (utile après suspension ou archivage)."""
        with self._cache_lock:
            engine = self._engines.pop(slug, None)
            if engine:
                engine.dispose()
                logger.info("Engine invalidé pour tenant '%s'", slug)

    def close_all(self) -> None:
        """Ferme tous les engines (appelé au shutdown de l'app)."""
        with self._cache_lock:
            for slug, engine in list(self._engines.items()):
                engine.dispose()
                logger.debug("Engine fermé pour tenant '%s'", slug)
            self._engines.clear()

    # ── création d'un nouveau tenant ─────────────────────────────────────────

    def create_tenant(
        self,
        master_db: Session,
        *,
        name: str,
        slug: str,
        plan: str = "PCG",
        admin_email: str,
        admin_password: str,
        demo_data: bool = False,
        files_root: str | None = None,
    ) -> mm.Tenant:
        """
        Crée un nouveau tenant de bout en bout :
          1. Valide l'unicité du slug
          2. Détermine l'URL DB et le chemin fichiers
          3. Enregistre dans la master DB
          4. Crée la DB PostgreSQL + schéma ORM
          5. Seed les données initiales
          6. Crée les répertoires fichiers
          7. Enregistre le mapping email→tenant
        """
        from fastapi import HTTPException, status
        from tenant_db_init import init_tenant_db, seed_tenant_data
        from tenant_file_service import tenant_file_service
        from seeders.master_seed import register_user_tenant

        existing = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Le slug '{slug}' est déjà utilisé",
            )

        db_url = _build_tenant_db_url(slug)
        _files_root = files_root or os.getenv("TENANTS_FILES_ROOT", "./data/tenants")
        files_path = str(tenant_file_service.get_tenant_root(slug))

        tenant = mm.Tenant(
            slug=slug,
            name=name,
            plan=mm.TenantPlan(plan),
            status=mm.TenantStatus.ACTIVE,
            db_url=db_url,
            files_path=files_path,
        )
        master_db.add(tenant)
        master_db.commit()
        master_db.refresh(tenant)

        try:
            init_tenant_db(db_url)
            seed_tenant_data(
                db_url,
                plan=plan,
                admin_email=admin_email,
                admin_password=admin_password,
                demo_data=demo_data,
            )
            tenant_file_service.init_tenant_dirs(slug)
            register_user_tenant(master_db, admin_email, slug)
        except Exception:
            master_db.delete(tenant)
            master_db.commit()
            self.invalidate(slug)
            raise

        logger.info("Tenant '%s' créé avec succès (plan=%s, admin=%s)", slug, plan, admin_email)
        return tenant


# Instance singleton
tenant_registry = TenantRegistry.get_instance()
