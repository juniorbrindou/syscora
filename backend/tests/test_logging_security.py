"""Tests de sécurité du logging (TICKET-146)."""
import logging

import pytest

from logging_config import SensitiveDataFilter, _scrub_path


class TestSensitiveDataFilter:
    def _make_record(self, path: str = "", message: str = "") -> logging.LogRecord:
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg=message, args=(), exc_info=None,
        )
        record.path = path
        return record

    def test_password_masque_dans_path(self):
        f = SensitiveDataFilter()
        r = self._make_record(path="/api/auth/login?password=secret123&email=user@test.com")
        f.filter(r)
        assert "secret123" not in r.path
        assert "***" in r.path

    def test_token_masque_dans_path(self):
        f = SensitiveDataFilter()
        r = self._make_record(path="/api/auth/refresh?token=abcdef123456")
        f.filter(r)
        assert "abcdef123456" not in r.path
        assert "***" in r.path

    def test_path_normal_non_modifie(self):
        f = SensitiveDataFilter()
        r = self._make_record(path="/api/factures?type=VENTE&statut=EMISE")
        f.filter(r)
        assert r.path == "/api/factures?type=VENTE&statut=EMISE"

    def test_path_tronque_a_200_chars(self):
        long_path = "/api/tiers?" + "a=" * 200
        scrubbed = _scrub_path(long_path)
        assert len(scrubbed) <= 200

    def test_email_param_masque(self):
        scrubbed = _scrub_path("/api/tiers?email=client@example.com&page=1")
        assert "client@example.com" not in scrubbed
        assert "page=1" in scrubbed


class TestExposeErrorDetailsWarning:
    def test_expose_error_details_en_prod_genere_warning(self, monkeypatch, capsys):
        import importlib
        import sys
        monkeypatch.setenv("ENV", "production")
        monkeypatch.setenv("SECRET_KEY", "x" * 64)
        monkeypatch.setenv("EXPOSE_ERROR_DETAILS", "true")
        monkeypatch.setenv("SMTP_PASSWORD", "some_password")
        if "config" in sys.modules:
            del sys.modules["config"]
        cfg = importlib.import_module("config")
        cfg.validate_production_config()
        captured = capsys.readouterr()
        assert "EXPOSE_ERROR_DETAILS" in captured.err
