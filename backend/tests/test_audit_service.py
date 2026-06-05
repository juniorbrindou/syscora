"""Tests get_client_ip — confiance X-Forwarded-For conditionnelle."""
import pytest
from starlette.requests import Request

import audit_service


def _request(headers: dict[str, str] | None = None, client_host: str = "10.0.0.5") -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_get_client_ip_ignores_x_forwarded_for_by_default(monkeypatch):
    monkeypatch.delenv("TRUST_PROXY_HEADERS", raising=False)
    monkeypatch.setattr(audit_service, "_TRUST_PROXY_HEADERS", False)

    req = _request({"X-Forwarded-For": "203.0.113.50"})
    assert audit_service.get_client_ip(req) == "10.0.0.5"


def test_get_client_ip_uses_x_forwarded_for_when_trust_enabled(monkeypatch):
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    monkeypatch.setattr(audit_service, "_TRUST_PROXY_HEADERS", True)

    req = _request({"X-Forwarded-For": "203.0.113.50, 10.0.0.1"})
    assert audit_service.get_client_ip(req) == "203.0.113.50"
