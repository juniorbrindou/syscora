"""Session et engine pour la base de données MASTER (registre des tenants)."""
from __future__ import annotations

import os
import re

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from master_models import MasterBase

load_dotenv()


def _build_master_url() -> str:
    """Retourne MASTER_DATABASE_URL. Si absent, dérive depuis DATABASE_URL."""
    master_url = os.getenv("MASTER_DATABASE_URL")
    if master_url:
        return master_url
    # Fallback : remplace le nom de DB de DATABASE_URL par syscora_master
    base_url = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/syscora")
    # Remplace la dernière portion du chemin (nom de la DB)
    derived = re.sub(r"/[^/]*$", "/syscora_master", base_url)
    return derived


MASTER_DATABASE_URL = _build_master_url()

master_engine = create_engine(MASTER_DATABASE_URL, pool_pre_ping=True)
MasterSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=master_engine)


def init_master_db() -> None:
    """Crée les tables master si elles n'existent pas encore."""
    MasterBase.metadata.create_all(bind=master_engine)


def get_master_db() -> Session:
    """Dépendance FastAPI : session vers la base MASTER."""
    db = MasterSessionLocal()
    try:
        yield db
    finally:
        db.close()
