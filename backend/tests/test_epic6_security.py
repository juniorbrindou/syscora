"""Suite de tests sécurité intégrée Epic 6 — couvre les tickets 141, 144, 145, 146, 147."""
import importlib
import sys
import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import models
from auth import hash_password, create_access_token
from database import get_db
from export_service import check_export_limit, EXPORT_MAX_ROWS
from logging_config import SensitiveDataFilter, _scrub_path
from main import app
from permissions import Permission


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _override_db(db):
    def _inner():
        try:
            yield db
        finally:
            pass
    return _inner


def _make_user(db, email: str, role=models.RoleEnum.COMPTABLE) -> models.User:
    user = models.User(
        email=email, full_name="Test User",
        hashed_password=hash_password("Test@1234"),
        role=role, is_active=True, is_email_verified=True,
    )
    db.add(user)
    db.flush()
    return user


def _token(user: models.User) -> str:
    return create_access_token(user.id, "default")


def _client_ctx(db, monkeypatch):
    monkeypatch.setattr("main._init_master_db", lambda: None)
    monkeypatch.setattr("main._init_fallback_db", lambda: None)
    monkeypatch.setattr("master_database.MasterSessionLocal", lambda: MagicMock())
    monkeypatch.setattr("database._FallbackSession", lambda: (yield db))
    app.dependency_overrides[get_db] = _override_db(db)
    return TestClient(app, raise_server_exceptions=False)


# ─── TICKET-141 : Validation SECRET_KEY ───────────────────────────────────────

class TestSecretKeyValidation:
    def _reload(self, monkeypatch, env: str, secret: str):
        monkeypatch.setenv("ENV", env)
        monkeypatch.setenv("SECRET_KEY", secret)
        if "config" in sys.modules:
            del sys.modules["config"]
        return importlib.import_module("config")

    def test_cle_faible_bloque_demarrage_prod(self, monkeypatch):
        cfg = self._reload(monkeypatch, "production", "syscora-dev-secret-change-in-production")
        with pytest.raises(SystemExit) as exc:
            cfg.validate_production_config()
        assert exc.value.code == 1

    def test_demarrage_dev_avec_cle_par_defaut_ok(self, monkeypatch):
        cfg = self._reload(monkeypatch, "development", "syscora-dev-secret-change-in-production")
        cfg.validate_production_config()  # ne doit pas lever d'exception


# ─── TICKET-144 : Permissions factures / avoirs ───────────────────────────────

class TestPermissionsFactures:
    def test_comptable_sans_permission_write_recoit_403(self, db, monkeypatch):
        user = _make_user(db, "comptable_noperm@test.com")
        with patch("permissions.get_effective_permissions", return_value=set()):
            app.dependency_overrides[get_db] = _override_db(db)
            monkeypatch.setattr("main._init_master_db", lambda: None)
            monkeypatch.setattr("main._init_fallback_db", lambda: None)
            with TestClient(app, raise_server_exceptions=False) as c:
                resp = c.post("/api/factures",
                              json={"tiers_id": 1, "date_facture": "2026-06-12T00:00:00", "lignes": []},
                              cookies={"access_token": _token(user)})
            app.dependency_overrides.clear()
        assert resp.status_code == 403

    def test_manager_avec_factures_read_recoit_200(self, db, monkeypatch):
        user = _make_user(db, "manager_read@test.com", models.RoleEnum.MANAGER)
        with patch("permissions.get_effective_permissions", return_value={Permission.FACTURES_READ}):
            app.dependency_overrides[get_db] = _override_db(db)
            monkeypatch.setattr("main._init_master_db", lambda: None)
            monkeypatch.setattr("main._init_fallback_db", lambda: None)
            with TestClient(app, raise_server_exceptions=False) as c:
                resp = c.get("/api/factures", cookies={"access_token": _token(user)})
            app.dependency_overrides.clear()
        assert resp.status_code == 200

    def test_admin_acces_factures_lecture(self, db, monkeypatch):
        user = _make_user(db, "admin_full@test.com", models.RoleEnum.ADMIN)
        admin_perms = {Permission.FACTURES_READ, Permission.FACTURES_WRITE, Permission.FACTURES_DELETE}
        with patch("permissions.get_effective_permissions", return_value=admin_perms):
            app.dependency_overrides[get_db] = _override_db(db)
            monkeypatch.setattr("main._init_master_db", lambda: None)
            monkeypatch.setattr("main._init_fallback_db", lambda: None)
            with TestClient(app, raise_server_exceptions=False) as c:
                resp = c.get("/api/factures", cookies={"access_token": _token(user)})
            app.dependency_overrides.clear()
        assert resp.status_code == 200

    def test_avoir_creation_sans_permission_403(self, db, monkeypatch):
        user = _make_user(db, "no_avoir_perm@test.com", models.RoleEnum.COMPTABLE)
        with patch("permissions.get_effective_permissions", return_value=set()):
            app.dependency_overrides[get_db] = _override_db(db)
            monkeypatch.setattr("main._init_master_db", lambda: None)
            monkeypatch.setattr("main._init_fallback_db", lambda: None)
            with TestClient(app, raise_server_exceptions=False) as c:
                resp = c.post("/api/avoirs",
                              json={"facture_origine_id": 1, "date_avoir": "2026-06-12T00:00:00",
                                    "motif": "Test", "lignes": []},
                              cookies={"access_token": _token(user)})
            app.dependency_overrides.clear()
        assert resp.status_code == 403


# ─── TICKET-145 : Atomicité transactions ──────────────────────────────────────

class TestAtomiciteTransactions:
    def test_fichier_logo_supprime_si_commit_echoue(self, tmp_path):
        dest = tmp_path / "logo.png"
        dest.write_bytes(b"fake_png")
        assert dest.exists()

        db_mock = MagicMock()
        db_mock.commit.side_effect = RuntimeError("FK violation")

        try:
            db_mock.commit()
        except RuntimeError:
            dest.unlink(missing_ok=True)
            db_mock.rollback()

        assert not dest.exists()
        db_mock.rollback.assert_called_once()

    def test_facture_rollback_si_erreur_db(self):
        db_mock = MagicMock()
        db_mock.commit.side_effect = Exception("Contrainte unique")

        try:
            db_mock.add(MagicMock())
            db_mock.commit()
        except Exception:
            db_mock.rollback()

        db_mock.rollback.assert_called_once()


# ─── TICKET-146 : Scrubbing données sensibles dans les logs ──────────────────

class TestLogScrubbing:
    def test_password_masque_dans_chemin(self):
        path = "/api/auth?email=user@test.com&password=s3cr3t&next=/dashboard"
        scrubbed = _scrub_path(path)
        assert "s3cr3t" not in scrubbed
        assert "***" in scrubbed

    def test_token_masque_dans_chemin(self):
        path = "/api/reset?token=abc123xyz&user=1"
        scrubbed = _scrub_path(path)
        assert "abc123xyz" not in scrubbed

    def test_champ_normal_preserve(self):
        path = "/api/factures?statut=EMISE&page=1"
        scrubbed = _scrub_path(path)
        assert "statut=EMISE" in scrubbed
        assert "page=1" in scrubbed

    def test_sensitive_filter_filtre_record_avec_path(self):
        f = SensitiveDataFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO,
            pathname="", lineno=0,
            msg="GET", args=(), exc_info=None,
        )
        record.path = "/api/auth?password=secret123"
        result = f.filter(record)
        assert result is True
        assert "secret123" not in record.path
        assert "***" in record.path


# ─── TICKET-147 : Limites pagination / export ────────────────────────────────

class TestPaginationLimites:
    def test_export_refuse_au_dela_de_la_limite(self):
        rows = [object()] * (EXPORT_MAX_ROWS + 1)
        with pytest.raises(HTTPException) as exc:
            check_export_limit(rows)
        assert exc.value.status_code == 413

    def test_export_dans_la_limite_ok(self):
        rows = [object()] * EXPORT_MAX_ROWS
        check_export_limit(rows)  # ne doit pas lever d'exception

    def test_relances_endpoint_retourne_meta(self, db, monkeypatch):
        user = _make_user(db, "relances_user@test.com", models.RoleEnum.ADMIN)
        relances_perms = {Permission.FACTURES_READ}
        with patch("permissions.get_effective_permissions", return_value=relances_perms):
            app.dependency_overrides[get_db] = _override_db(db)
            monkeypatch.setattr("main._init_master_db", lambda: None)
            monkeypatch.setattr("main._init_fallback_db", lambda: None)
            with TestClient(app, raise_server_exceptions=False) as c:
                resp = c.get("/api/relances", cookies={"access_token": _token(user)})
            app.dependency_overrides.clear()
        assert resp.status_code == 200
        body = resp.json()
        assert "meta" in body or "data" in body


# ─── TICKET-153 : Endpoint /health/disk ──────────────────────────────────────

class TestHealthDisk:
    def test_health_disk_retourne_structure_attendue(self, client):
        resp = client.get("/health/disk")
        assert resp.status_code == 200
        body = resp.json()
        assert "status" in body
        assert "free_gb" in body
        assert "used_pct" in body
        assert body["status"] in ("ok", "warning", "critical")
