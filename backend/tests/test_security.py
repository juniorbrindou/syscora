"""Tests durcissement sécurité (066–072)."""
import json

import pytest
from starlette.requests import Request

import schemas
from main import EXPOSE_ERROR_DETAILS, generic_exception_handler, validation_exception_handler
from fastapi.exceptions import RequestValidationError


class TestProductionErrorMasking:
    @pytest.mark.asyncio
    async def test_generic_exception_hides_details_when_not_exposed(self, monkeypatch):
        monkeypatch.setattr("main.EXPOSE_ERROR_DETAILS", False)
        scope = {"type": "http", "method": "GET", "path": "/test", "headers": []}
        request = Request(scope)
        request.state.trace_id = "trace-test-500"

        response = await generic_exception_handler(
            request,
            RuntimeError("SQL leak: SELECT * FROM users WHERE secret=42"),
        )
        body = json.loads(response.body)

        assert response.status_code == 500
        assert "SQL leak" not in body["message"]
        assert body.get("error", {}).get("detail") in (None, "")

    @pytest.mark.asyncio
    async def test_validation_error_hides_raw_errors_when_not_exposed(self, monkeypatch):
        monkeypatch.setattr("main.EXPOSE_ERROR_DETAILS", False)
        scope = {"type": "http", "method": "POST", "path": "/test", "headers": []}
        request = Request(scope)
        request.state.trace_id = "trace-test-422"

        exc = RequestValidationError([
            {"loc": ("body", "email"), "msg": "value is not a valid email", "type": "value_error"},
        ])
        response = await validation_exception_handler(request, exc)
        body = json.loads(response.body)

        assert response.status_code == 422
        assert body.get("error", {}).get("detail") in (None, "")


class TestCsrfProtection:
    def test_mutating_request_without_csrf_rejected_with_cookie_auth(self, client, admin_user):
        login = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "Admin@2024",
        })
        assert login.status_code == 200
        assert client.cookies.get("access_token")
        assert client.cookies.get("csrf_token")

        resp = client.post("/api/auth/logout")
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

    def test_mutating_request_with_csrf_succeeds(self, client, admin_user):
        login = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "Admin@2024",
        })
        assert login.status_code == 200
        csrf = client.cookies.get("csrf_token")

        resp = client.post(
            "/api/auth/logout",
            headers={"X-CSRF-Token": csrf},
        )
        assert resp.status_code == 200


class TestLoginResponse:
    def test_login_does_not_return_access_token_in_body(self, client, admin_user):
        resp = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "Admin@2024",
        })
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "access_token" not in data
        assert data["user"]["email"] == admin_user.email
        assert client.cookies.get("access_token")


class TestUserCreatePassword:
    def test_user_create_rejects_short_password(self):
        with pytest.raises(ValueError):
            schemas.UserCreate(
                email="a@b.com",
                full_name="Test",
                password="short",
            )


class TestVerifyEmailPassword:
    def test_verify_email_sets_password(self, client, db, unverified_user):
        from datetime import datetime, timedelta, timezone

        import models
        from auth import verify_password

        token = "verify-with-password"
        db.add(models.EmailVerificationToken(
            user_id=unverified_user.id,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        ))
        db.commit()

        resp = client.post("/api/auth/verify-email", json={
            "token": token,
            "new_password": "MonMotDePasse1",
        })
        assert resp.status_code == 200

        db.refresh(unverified_user)
        assert unverified_user.is_email_verified is True
        assert verify_password("MonMotDePasse1", unverified_user.hashed_password)

        login = client.post("/api/auth/login", json={
            "email": unverified_user.email,
            "password": "MonMotDePasse1",
        })
        assert login.status_code == 200
