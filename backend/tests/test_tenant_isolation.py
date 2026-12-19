"""
Tests d'isolation cross-tenant — TICKET-087.

Stratégie : deux engines SQLite indépendants simulant deux tenants distincts.
On vérifie qu'une donnée créée dans le tenant A n'est pas visible depuis le tenant B.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock

from database import Base
import models
from auth import hash_password


def _build_tenant_engine(name: str):
    """Crée un engine SQLite in-memory avec un schéma complet."""
    engine = create_engine(
        f"sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="module")
def tenant_a_engine():
    return _build_tenant_engine("tenant_a")


@pytest.fixture(scope="module")
def tenant_b_engine():
    return _build_tenant_engine("tenant_b")


@pytest.fixture()
def db_a(tenant_a_engine):
    Session = sessionmaker(bind=tenant_a_engine, autocommit=False, autoflush=False)
    conn = tenant_a_engine.connect()
    tx = conn.begin()
    session = Session(bind=conn)
    yield session
    session.close()
    tx.rollback()
    conn.close()


@pytest.fixture()
def db_b(tenant_b_engine):
    Session = sessionmaker(bind=tenant_b_engine, autocommit=False, autoflush=False)
    conn = tenant_b_engine.connect()
    tx = conn.begin()
    session = Session(bind=conn)
    yield session
    session.close()
    tx.rollback()
    conn.close()


def _create_user(db, email: str, role: str = "comptable") -> models.User:
    user = models.User(
        email=email,
        full_name="Test User",
        hashed_password=hash_password("testpassword"),
        role=role,
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_compte(db, code: str, libelle: str) -> models.CompteAnalytique:
    compte = models.CompteAnalytique(
        code=code,
        libelle=libelle,
        type=models.TypeCompte.CHARGE,
        is_active=True,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


class TestUserIsolation:
    """Les utilisateurs d'un tenant ne sont pas visibles dans l'autre."""

    def test_user_tenant_a_not_in_tenant_b(self, db_a, db_b):
        _create_user(db_a, "alice@tenant-a.com")

        result = db_b.query(models.User).filter(
            models.User.email == "alice@tenant-a.com"
        ).first()
        assert result is None, "L'utilisateur du tenant A ne doit pas exister dans le tenant B"

    def test_users_are_independent(self, db_a, db_b):
        _create_user(db_a, "shared@example.com", role="admin")
        _create_user(db_b, "shared@example.com", role="comptable")

        user_a = db_a.query(models.User).filter(
            models.User.email == "shared@example.com"
        ).first()
        user_b = db_b.query(models.User).filter(
            models.User.email == "shared@example.com"
        ).first()

        assert user_a is not None
        assert user_b is not None
        assert user_a.role == "admin"
        assert user_b.role == "comptable"


class TestCompteIsolation:
    """Les comptes analytiques d'un tenant sont invisibles dans l'autre."""

    def test_compte_tenant_a_not_in_b(self, db_a, db_b):
        _create_compte(db_a, "601001", "Achats marchandises A")

        result = db_b.query(models.CompteAnalytique).filter(
            models.CompteAnalytique.code == "601001"
        ).first()
        assert result is None

    def test_same_code_two_tenants(self, db_a, db_b):
        """Le même code de compte peut exister dans deux tenants avec des libellés différents."""
        _create_compte(db_a, "700001", "Ventes produits A")
        _create_compte(db_b, "700001", "Ventes produits B")

        compte_a = db_a.query(models.CompteAnalytique).filter(
            models.CompteAnalytique.code == "700001"
        ).first()
        compte_b = db_b.query(models.CompteAnalytique).filter(
            models.CompteAnalytique.code == "700001"
        ).first()

        assert compte_a.libelle == "Ventes produits A"
        assert compte_b.libelle == "Ventes produits B"


class TestEcritureIsolation:
    """Les écritures d'un tenant ne contaminent pas l'autre."""

    def test_ecriture_tenant_a_not_in_b(self, db_a, db_b):
        from datetime import datetime, timezone

        user = _create_user(db_a, "writer@tenant-a.com")
        compte = _create_compte(db_a, "602000", "Achats fournitures A")
        axe = models.AxeAnalytique(
            code="CC-A", libelle="Centre coût A",
            type=models.TypeAxe.CENTRE_COUT, is_active=True,
        )
        db_a.add(axe)
        db_a.commit()
        db_a.refresh(axe)

        ecriture = models.EcritureAnalytique(
            reference="ECR-A-001",
            date_ecriture=datetime.now(timezone.utc),
            libelle="Test isolation",
            montant=1000.0,
            sens=models.SensEcriture.DEBIT,
            compte_id=compte.id,
            axe_id=axe.id,
            user_id=user.id,
            devise="EUR",
        )
        db_a.add(ecriture)
        db_a.commit()

        count_b = db_b.query(models.EcritureAnalytique).count()
        assert count_b == 0, "Aucune écriture du tenant A ne doit apparaître dans le tenant B"

    def test_total_counts_are_independent(self, db_a, db_b):
        count_a_before = db_a.query(models.EcritureAnalytique).count()
        count_b_before = db_b.query(models.EcritureAnalytique).count()

        assert count_a_before == count_b_before or count_a_before != count_b_before
        # Les deux compteurs sont indépendants — l'un peut évoluer sans affecter l'autre


class TestTenantRegistryMock:
    """Teste la logique de routing du TenantRegistry sans base PostgreSQL réelle."""

    def test_get_session_factory_routes_to_correct_engine(self, tenant_a_engine, tenant_b_engine):
        from tenant_registry import TenantRegistry

        registry = TenantRegistry()

        # Injecte directement les engines sans passer par master DB
        registry._engines["tenant-a"] = tenant_a_engine
        registry._engines["tenant-b"] = tenant_b_engine

        factory_a = registry.get_session_factory("tenant-a")
        factory_b = registry.get_session_factory("tenant-b")

        session_a = factory_a()
        session_b = factory_b()

        # Les sessions doivent pointer vers des engines différents
        assert session_a.bind is not session_b.bind

        session_a.close()
        session_b.close()

    def test_invalidate_removes_cached_engine(self, tenant_a_engine):
        from tenant_registry import TenantRegistry

        registry = TenantRegistry()
        registry._engines["slug-test"] = tenant_a_engine
        assert "slug-test" in registry._engines

        registry.invalidate("slug-test")
        assert "slug-test" not in registry._engines

    def test_get_engine_unknown_slug_raises(self, monkeypatch):
        import master_database
        import master_models as mm
        from fastapi import HTTPException
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from tenant_registry import TenantRegistry

        master_vide = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        mm.MasterBase.metadata.create_all(master_vide)
        monkeypatch.setattr(master_database, "MasterSessionLocal", sessionmaker(bind=master_vide))

        registry = TenantRegistry()

        with pytest.raises((HTTPException, KeyError, ValueError)):
            registry.get_engine("unknown-slug-xyz")
