"""Tests de sécurité de la configuration (TICKET-141)."""
import sys
import os
import importlib
import pytest


def _reload_config(monkeypatch, env: str, secret: str):
    """Recharge config.py avec les vars d'env données."""
    monkeypatch.setenv("ENV", env)
    monkeypatch.setenv("SECRET_KEY", secret)
    if "config" in sys.modules:
        del sys.modules["config"]
    return importlib.import_module("config")


class TestValidateProductionConfig:
    def test_weak_key_in_production_exits(self, monkeypatch):
        """validate_production_config() doit appeler sys.exit(1) en prod avec clé faible."""
        cfg = _reload_config(
            monkeypatch,
            "production",
            "syscora-super-secret-key-change-this-in-production-2024",
        )
        with pytest.raises(SystemExit) as exc_info:
            cfg.validate_production_config()
        assert exc_info.value.code == 1

    def test_empty_key_in_production_exits(self, monkeypatch):
        cfg = _reload_config(monkeypatch, "production", "")
        with pytest.raises(SystemExit):
            cfg.validate_production_config()

    def test_strong_key_in_production_ok(self, monkeypatch):
        import secrets
        strong = secrets.token_urlsafe(64)
        cfg = _reload_config(monkeypatch, "production", strong)
        monkeypatch.setenv("SMTP_PASSWORD", "some_password")
        cfg.validate_production_config()  # ne doit pas lever d'exception

    def test_weak_key_in_development_ok(self, monkeypatch):
        """En développement, la clé par défaut doit être acceptée."""
        cfg = _reload_config(
            monkeypatch,
            "development",
            "syscora-super-secret-key-change-this-in-production-2024",
        )
        cfg.validate_production_config()  # pas d'exception attendue

    def test_is_production_flag(self, monkeypatch):
        cfg = _reload_config(monkeypatch, "production", "irrelevant")
        assert cfg.IS_PRODUCTION is True

    def test_is_development_flag(self, monkeypatch):
        cfg = _reload_config(monkeypatch, "development", "irrelevant")
        assert cfg.IS_PRODUCTION is False
