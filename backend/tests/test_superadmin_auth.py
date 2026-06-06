"""Tests authentification SuperAdmin — TICKET-091."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from auth import create_superadmin_access_token, hash_password
from database import get_db
from main import app
from master_database import get_master_db
import master_models as mm

MASTER_TEST_URL = "sqlite:///:memory:"
master_engine = create_engine(MASTER_TEST_URL, connect_args={"check_same_thread": False})
MasterTestingSession = sessionmaker(autocommit=False, autoflush=False, bind=master_engine)


@pytest.fixture(scope="module", autouse=True)
def create_master_tables():
    mm.MasterBase.metadata.create_all(bind=master_engine)
    yield
    mm.MasterBase.metadata.drop_all(bind=master_engine)


@pytest.fixture()
def master_db():
    conn = master_engine.connect()
    tx = conn.begin()
    session = MasterTestingSession(bind=conn)
    yield session
    session.close()
    tx.rollback()
    conn.close()


@pytest.fixture()
def superadmin_client(db, master_db, monkeypatch):
    monkeypatch.setattr("main._init_master_db", lambda: None)
    monkeypatch.setattr("main._init_fallback_db", lambda: None)

    class _TestSessionFactory:
        def __call__(self):
            return db

    monkeypatch.setattr("database._FallbackSession", _TestSessionFactory())
    monkeypatch.setattr("master_database.MasterSessionLocal", lambda: master_db)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    def override_get_master_db():
        try:
            yield master_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_master_db] = override_get_master_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def superadmin_user(master_db):
    email = "superadmin-test@syscora.io"
    admin = mm.SuperAdmin(email=email, hashed_password=hash_password("Super@2024"), is_active=True)
    master_db.add(admin)
    master_db.commit()
    master_db.refresh(admin)
    return admin


class TestSuperadminAuth:
    def test_login_success(self, superadmin_client, superadmin_user):
        resp = superadmin_client.post(
            "/api/superadmin/login",
            json={"email": superadmin_user.email, "password": "Super@2024"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["role"] == "superadmin"
        assert "superadmin_token" in resp.cookies

    def test_login_invalid_password(self, superadmin_client, superadmin_user):
        resp = superadmin_client.post(
            "/api/superadmin/login",
            json={"email": superadmin_user.email, "password": "wrong"},
        )
        assert resp.status_code == 401

    def test_tenants_requires_auth(self, superadmin_client):
        resp = superadmin_client.get("/api/superadmin/tenants")
        assert resp.status_code == 401

    def test_tenants_with_token(self, superadmin_client, superadmin_user, master_db):
        tenant = mm.Tenant(
            slug="demo",
            name="Demo",
            status=mm.TenantStatus.ACTIVE,
            plan=mm.TenantPlan.PCG,
            db_url="sqlite:///:memory:",
            files_path="/tmp/demo",
        )
        master_db.add(tenant)
        master_db.commit()

        login = superadmin_client.post(
            "/api/superadmin/login",
            json={"email": superadmin_user.email, "password": "Super@2024"},
        )
        token = login.cookies.get("superadmin_token")
        resp = superadmin_client.get(
            "/api/superadmin/tenants",
            cookies={"superadmin_token": token},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] == 1
        assert data["tenants"][0]["slug"] == "demo"

    def test_superadmin_token_rejected_on_tenant_routes(self, api_client):
        token = create_superadmin_access_token("superadmin@syscora.local")
        resp = api_client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401
