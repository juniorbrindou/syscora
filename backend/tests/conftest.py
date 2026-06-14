"""
Fixtures partagées pour tous les tests Syscora.

Stratégie :
- Base SQLite en mémoire (pas de PostgreSQL requis en CI)
- Chaque test obtient une session isolée via transaction rollback
- Client HTTP TestClient sans seed PostgreSQL (lifespan neutralisé)
"""
import os

# Neutralise SMTP pour éviter d'envoyer de vrais emails lors de l'exécution des tests
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ.setdefault("DISABLE_SCHEDULER", "1")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app
from auth import hash_password, login_rate_limiter, resend_verification_rate_limiter, forgot_password_rate_limiter, token_auth_rate_limiter, refresh_rate_limiter
import models

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Vide l'historique des rate limiters entre chaque test."""
    for limiter in (login_rate_limiter, resend_verification_rate_limiter, forgot_password_rate_limiter, token_auth_rate_limiter, refresh_rate_limiter):
        limiter.history.clear()
    yield
    for limiter in (login_rate_limiter, resend_verification_rate_limiter, forgot_password_rate_limiter, token_auth_rate_limiter, refresh_rate_limiter):
        limiter.history.clear()


@pytest.fixture()
def client(db, monkeypatch):
    """Client HTTP sans init master/fallback au lifespan."""
    monkeypatch.setattr("main._init_master_db", lambda: None)
    monkeypatch.setattr("main._init_fallback_db", lambda: None)

    class _FakeQuery:
        def filter(self, *args, **kwargs):
            return self

        def join(self, *args, **kwargs):
            return self

        def all(self):
            return []

    class _FakeMaster:
        def query(self, *args, **kwargs):
            return _FakeQuery()

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr("master_database.MasterSessionLocal", lambda: _FakeMaster())

    class _TestSessionFactory:
        def __call__(self):
            return db

    monkeypatch.setattr("database._FallbackSession", _TestSessionFactory())

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def api_client(client):
    """Alias de client pour les tests API hérités des tickets Phase 2."""
    return client


@pytest.fixture()
def admin_user(db):
    user = models.User(
        email="test_admin@syscora.com",
        full_name="Admin Test",
        hashed_password=hash_password("Admin@2024"),
        role=models.RoleEnum.ADMIN,
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def comptable_user(db):
    user = models.User(
        email="test_comptable@syscora.com",
        full_name="Comptable Test",
        hashed_password=hash_password("Test@1234"),
        role=models.RoleEnum.COMPTABLE,
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def unverified_user(db):
    user = models.User(
        email="unverified@syscora.com",
        full_name="Non vérifié",
        hashed_password=hash_password("Test@1234"),
        role=models.RoleEnum.COMPTABLE,
        is_active=True,
        is_email_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def admin_token(admin_user):
    from datetime import datetime, timedelta, timezone
    from jose import jwt
    from auth import ALGORITHM, SECRET_KEY

    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {"sub": str(admin_user.id), "exp": expire, "type": "access"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


@pytest.fixture()
def comptable_token(comptable_user):
    from datetime import datetime, timedelta, timezone
    from jose import jwt
    from auth import ALGORITHM, SECRET_KEY

    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {"sub": str(comptable_user.id), "exp": expire, "type": "access"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


@pytest.fixture()
def csrf_headers():
    return {}


@pytest.fixture()
def auth_headers(admin_token, csrf_headers):
    headers = {"Authorization": f"Bearer {admin_token}"}
    headers.update(csrf_headers)
    return headers


@pytest.fixture()
def comptable_headers(comptable_token):
    return {"Authorization": f"Bearer {comptable_token}"}


@pytest.fixture()
def sample_compte_analytique(db):
    compte = models.CompteAnalytique(
        code="601000",
        libelle="Achats de marchandises",
        type=models.TypeCompte.CHARGE,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


@pytest.fixture()
def sample_axe(db):
    axe = models.AxeAnalytique(
        code="CC-TEST",
        libelle="Centre de test",
        type=models.TypeAxe.CENTRE_COUT,
    )
    db.add(axe)
    db.commit()
    db.refresh(axe)
    return axe


@pytest.fixture()
def sample_classe(db):
    classe = models.ClasseComptable(numero=6, libelle="Comptes de charges")
    db.add(classe)
    db.commit()
    db.refresh(classe)
    return classe


@pytest.fixture()
def sample_compte_general(db, sample_classe):
    compte = models.CompteGeneral(
        numero="607000",
        libelle="Achats de marchandises",
        type=models.TypeCompteGeneral.CHARGE,
        classe_id=sample_classe.id,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


@pytest.fixture()
def sample_journal(db):
    journal = models.Journal(
        code="OD",
        libelle="Opérations Diverses",
        type=models.TypeJournal.OPERATIONS_DIVERSES,
    )
    db.add(journal)
    db.commit()
    db.refresh(journal)
    return journal


@pytest.fixture()
def sample_tiers(db):
    tiers = models.Tiers(
        code="CLI-001",
        raison_sociale="Client Test SARL",
        type=models.TypeTiers.CLIENT,
    )
    db.add(tiers)
    db.commit()
    db.refresh(tiers)
    return tiers
