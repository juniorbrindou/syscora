"""Initialisation du schéma d'une base de données tenant."""
from __future__ import annotations

import logging
import re

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from database import Base

logger = logging.getLogger("syscora.tenant_db")


def _postgres_admin_url(master_db_url: str) -> str:
    """Dérive une URL de connexion vers la base 'postgres' (admin)."""
    return re.sub(r"/[^/]*$", "/postgres", master_db_url)


def create_tenant_database(db_url: str) -> None:
    """Crée la base PostgreSQL pour un tenant si elle n'existe pas."""
    from master_database import MASTER_DATABASE_URL

    db_name = db_url.rsplit("/", 1)[-1]
    admin_url = _postgres_admin_url(MASTER_DATABASE_URL)

    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": db_name},
        ).first()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{db_name}"'))
            logger.info("Base de données créée : %s", db_name)
        else:
            logger.debug("Base de données déjà existante : %s", db_name)
    engine.dispose()


def init_tenant_schema(db_url: str) -> None:
    """Applique le schéma ORM complet sur la base tenant."""
    engine = create_engine(db_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)
    engine.dispose()
    logger.info("Schéma tenant initialisé sur : %s", db_url.rsplit("/", 1)[-1])


def init_tenant_db(db_url: str) -> None:
    """Crée la DB PostgreSQL + initialise le schéma (opération idempotente)."""
    create_tenant_database(db_url)
    init_tenant_schema(db_url)


def seed_tenant_data(
    db_url: str,
    *,
    plan: str = "SYSCOHADA",
    admin_email: str,
    admin_password: str,
    demo_data: bool = False,
) -> None:
    """Seed les données initiales dans une DB tenant fraîchement créée."""
    from seeders.orchestrator import seed_all_for_tenant
    import models

    plan_enum = models.PlanComptable(plan)
    engine = create_engine(db_url, pool_pre_ping=True)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = Session()
    try:
        seed_all_for_tenant(
            db,
            plan=plan_enum,
            admin_email=admin_email,
            admin_password=admin_password,
            demo_data=demo_data,
        )
    finally:
        db.close()
        engine.dispose()
