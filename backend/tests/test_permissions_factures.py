"""Tests de permission sur les routes factures/avoirs/relances (TICKET-144)."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

import models
from auth import hash_password, create_access_token
from permissions import Permission, PermissionChecker
from database import get_db
from main import app


def _override_db(db):
    def _inner():
        try:
            yield db
        finally:
            pass
    return _inner


def _get_token(user: models.User) -> str:
    return create_access_token(user.id, "default")


class TestFacturesPermissions:
    """Vérifie que PermissionChecker bloque les utilisateurs sans permission."""

    def test_list_factures_sans_permission_retourne_403(self, db, monkeypatch):
        """Un user sans factures.read doit recevoir 403 sur GET /factures."""
        monkeypatch.setattr("main._init_master_db", lambda: None)
        monkeypatch.setattr("main._init_fallback_db", lambda: None)

        user = models.User(
            email="no_perm@test.com",
            full_name="No Perm",
            hashed_password=hash_password("Test@1234"),
            role=models.RoleEnum.MANAGER,
            is_active=True,
            is_email_verified=True,
        )
        db.add(user)
        db.flush()

        # Override get_effective_permissions pour retourner un set vide
        with patch("permissions.get_effective_permissions", return_value=set()):
            app.dependency_overrides[get_db] = _override_db(db)
            with TestClient(app, raise_server_exceptions=False) as c:
                token = _get_token(user)
                resp = c.get(
                    "/api/factures",
                    cookies={"access_token": token},
                )
            app.dependency_overrides.clear()

        assert resp.status_code == 403

    def test_list_factures_avec_permission_retourne_200(self, db, monkeypatch):
        """Un user avec factures.read doit recevoir 200 sur GET /factures."""
        monkeypatch.setattr("main._init_master_db", lambda: None)
        monkeypatch.setattr("main._init_fallback_db", lambda: None)

        user = models.User(
            email="read_perm@test.com",
            full_name="Read Perm",
            hashed_password=hash_password("Test@1234"),
            role=models.RoleEnum.MANAGER,
            is_active=True,
            is_email_verified=True,
        )
        db.add(user)
        db.flush()

        with patch("permissions.get_effective_permissions", return_value={Permission.FACTURES_READ}):
            app.dependency_overrides[get_db] = _override_db(db)
            with TestClient(app, raise_server_exceptions=False) as c:
                token = _get_token(user)
                resp = c.get(
                    "/api/factures",
                    cookies={"access_token": token},
                )
            app.dependency_overrides.clear()

        assert resp.status_code == 200

    def test_create_facture_sans_write_permission_retourne_403(self, db, monkeypatch):
        """Un user avec uniquement factures.read ne peut pas créer de facture."""
        monkeypatch.setattr("main._init_master_db", lambda: None)
        monkeypatch.setattr("main._init_fallback_db", lambda: None)

        user = models.User(
            email="readonly@test.com",
            full_name="Read Only",
            hashed_password=hash_password("Test@1234"),
            role=models.RoleEnum.MANAGER,
            is_active=True,
            is_email_verified=True,
        )
        db.add(user)
        db.flush()

        with patch("permissions.get_effective_permissions", return_value={Permission.FACTURES_READ}):
            app.dependency_overrides[get_db] = _override_db(db)
            with TestClient(app, raise_server_exceptions=False) as c:
                token = _get_token(user)
                resp = c.post(
                    "/api/factures",
                    json={
                        "tiers_id": 1,
                        "date_facture": "2026-06-12T00:00:00",
                        "lignes": [],
                    },
                    cookies={"access_token": token},
                )
            app.dependency_overrides.clear()

        assert resp.status_code == 403
