"""Session SQLAlchemy tenant-aware.

get_db() résout le tenant depuis request.state.tenant_slug (injecté par TenantMiddleware).
En l'absence de contexte tenant (dev, CLI, tests), utilise DATABASE_URL comme fallback.
"""
from __future__ import annotations

import os
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from starlette.requests import Request

load_dotenv()

_FALLBACK_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres@localhost:5432/syscora",
)
_fallback_engine: Engine = create_engine(_FALLBACK_URL, pool_pre_ping=True)
_FallbackSession = sessionmaker(autocommit=False, autoflush=False, bind=_fallback_engine)
SessionLocal = _FallbackSession



class Base(DeclarativeBase):
    pass


def get_db(request: Request) -> Generator[Session, None, None]:
    """
    Dépendance FastAPI : retourne une session vers la DB du tenant courant.
    Le tenant est résolu depuis request.state.tenant_slug (posé par TenantMiddleware).
    """
    tenant_slug: str | None = getattr(request.state, "tenant_slug", None)

    if tenant_slug:
        from tenant_registry import tenant_registry
        session_factory = tenant_registry.get_session_factory(tenant_slug)
        db = session_factory()
    else:
        # Fallback mono-tenant (dev / CLI / routes non-tenant)
        db = _FallbackSession()

    try:
        yield db
    finally:
        db.close()
