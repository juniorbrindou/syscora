"""Tests unitaires email_service (mock SMTP)."""
from email import message_from_string
from unittest.mock import MagicMock, patch

import pytest

import email_service


def _plain_body(raw_message: str) -> str:
    msg = message_from_string(raw_message)
    for part in msg.walk():
        if part.get_content_type() == "text/plain":
            payload = part.get_payload(decode=True)
            if payload:
                return payload.decode()
    return raw_message


@pytest.fixture(autouse=True)
def smtp_credentials(monkeypatch):
    monkeypatch.setenv("SMTP_USER", "test@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:4200")
    monkeypatch.setenv("SMTP_FROM", "noreply@test.local")
    email_service.SMTP_USER = "test@example.com"
    email_service.SMTP_PASSWORD = "secret"
    email_service.FRONTEND_URL = "http://localhost:4200"
    email_service.SMTP_FROM = "noreply@test.local"


@patch("email_service.smtplib.SMTP")
def test_send_verification_email_uses_frontend_url(mock_smtp):
    server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = server

    email_service.send_verification_email("user@test.com", "Alice", "tok-verify")

    server.sendmail.assert_called_once()
    _, _, raw = server.sendmail.call_args[0]
    body = _plain_body(raw)
    assert "http://localhost:4200/verify-email?token=tok-verify" in body


@patch("email_service.smtplib.SMTP")
def test_send_password_reset_email_uses_reset_path(mock_smtp):
    server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = server

    email_service.send_password_reset_email("user@test.com", "Bob", "tok-reset")

    _, _, raw = server.sendmail.call_args[0]
    body = _plain_body(raw)
    assert "http://localhost:4200/reset-password?token=tok-reset" in body


def test_dev_mode_does_not_log_sensitive_email_content(monkeypatch, caplog):
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    email_service.SMTP_USER = None
    email_service.SMTP_PASSWORD = None

    with caplog.at_level("WARNING"):
        email_service.send_verification_email(
            "dev@test.com",
            "Dev",
            "tok-dev",
            temp_password="TempSecret99!",
        )

    messages = " ".join(r.message for r in caplog.records)
    assert "SMTP non configuré" in messages
    assert "corps non journalisé" in messages
    assert "tok-dev" not in messages
    assert "TempSecret99!" not in messages
    assert "Corps texte" not in messages
