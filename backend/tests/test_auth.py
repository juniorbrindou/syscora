"""Tests d'authentification."""
from datetime import datetime, timedelta, timezone

import pytest

from auth import hash_password
import models


class TestLogin:
    def test_login_success(self, client, admin_user):
        resp = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "Admin@2024",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "user" in data["data"]
        assert "access_token" not in data["data"]
        assert data["data"]["user"]["email"] == admin_user.email

    def test_login_wrong_password(self, client, admin_user):
        resp = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "mauvais",
        })
        assert resp.status_code == 401

    def test_login_unknown_email(self, client):
        resp = client.post("/api/auth/login", json={
            "email": "inconnu@example.com",
            "password": "Test@1234",
        })
        assert resp.status_code == 401

    def test_login_inactive_user(self, client, db):
        user = models.User(
            email="inactif@syscora.com",
            full_name="Inactif",
            hashed_password=hash_password("Test@1234"),
            role=models.RoleEnum.COMPTABLE,
            is_active=False,
        )
        db.add(user)
        db.commit()
        resp = client.post("/api/auth/login", json={"email": "inactif@syscora.com", "password": "Test@1234"})
        assert resp.status_code == 403

    def test_login_email_not_verified(self, client, unverified_user):
        resp = client.post("/api/auth/login", json={
            "email": unverified_user.email,
            "password": "Test@1234",
        })
        assert resp.status_code == 403
        assert resp.json()["message"] == "EMAIL_NOT_VERIFIED"


class TestVerifyEmail:
    def test_verify_email_success(self, client, db, unverified_user):
        token = "verify-token-ok"
        db.add(models.EmailVerificationToken(
            user_id=unverified_user.id,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        ))
        db.commit()

        resp = client.post("/api/auth/verify-email", json={"token": token})
        assert resp.status_code == 200

        db.refresh(unverified_user)
        assert unverified_user.is_email_verified is True

        login = client.post("/api/auth/login", json={
            "email": unverified_user.email,
            "password": "Test@1234",
        })
        assert login.status_code == 200

    def test_verify_email_invalid_token(self, client):
        resp = client.post("/api/auth/verify-email", json={"token": "invalid"})
        assert resp.status_code == 400


class TestPasswordReset:
    def test_forgot_password_neutral_response(self, client, admin_user):
        resp = client.post("/api/auth/forgot-password", json={"email": admin_user.email})
        assert resp.status_code == 200
        assert "email" in resp.json()["message"].lower()

    def test_reset_password_success(self, client, db, admin_user):
        token = "reset-token-ok"
        db.add(models.PasswordResetToken(
            user_id=admin_user.id,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        ))
        db.commit()

        resp = client.post("/api/auth/reset-password", json={
            "token": token,
            "new_password": "NouveauAdmin@2024",
        })
        assert resp.status_code == 200

        login = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "NouveauAdmin@2024",
        })
        assert login.status_code == 200


class TestResendVerification:
    def test_resend_verification_neutral(self, client, unverified_user):
        resp = client.post("/api/auth/resend-verification", json={"email": unverified_user.email})
        assert resp.status_code == 200

    def test_resend_verification_rate_limited(self, client, unverified_user):
        for _ in range(3):
            client.post("/api/auth/resend-verification", json={"email": unverified_user.email})
        resp = client.post("/api/auth/resend-verification", json={"email": unverified_user.email})
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers


class TestForgotPasswordRateLimit:
    def test_forgot_password_rate_limited(self, client):
        for _ in range(3):
            client.post("/api/auth/forgot-password", json={"email": "quelconque@test.com"})
        resp = client.post("/api/auth/forgot-password", json={"email": "quelconque@test.com"})
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers


class TestTokenAuthRateLimit:
    def test_reset_password_rate_limited(self, client):
        for _ in range(5):
            client.post("/api/auth/reset-password", json={"token": "fake", "new_password": "X@12345"})
        resp = client.post("/api/auth/reset-password", json={"token": "fake", "new_password": "X@12345"})
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers

    def test_verify_email_rate_limited(self, client):
        for _ in range(5):
            client.post("/api/auth/verify-email", json={"token": "fake"})
        resp = client.post("/api/auth/verify-email", json={"token": "fake"})
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers


class TestMe:
    def test_get_me(self, client, auth_headers, admin_user):
        resp = client.get("/api/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["email"] == admin_user.email

    def test_get_me_no_token(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_update_profile(self, client, auth_headers):
        resp = client.put("/api/me", headers=auth_headers, json={"full_name": "Nouveau Nom"})
        assert resp.status_code == 200
        assert resp.json()["data"]["full_name"] == "Nouveau Nom"

    def test_change_password_wrong_current(self, client, auth_headers):
        resp = client.put("/api/me/password", headers=auth_headers, json={
            "current_password": "mauvais",
            "new_password": "Nouveau@2024",
        })
        assert resp.status_code == 400

    def test_change_password_success(self, client, auth_headers):
        resp = client.put("/api/me/password", headers=auth_headers, json={
            "current_password": "Admin@2024",
            "new_password": "NouveauAdmin@2024",
        })
        assert resp.status_code == 200


class TestLogout:
    def test_logout(self, client, auth_headers):
        resp = client.post("/api/auth/logout", headers=auth_headers)
        assert resp.status_code == 200

    def test_access_after_logout(self, client, admin_user):
        login = client.post("/api/auth/login", json={"email": admin_user.email, "password": "Admin@2024"})
        assert login.status_code == 200
        token = login.cookies.get("access_token")
        csrf = login.cookies.get("csrf_token")
        headers = {"Authorization": f"Bearer {token}", "X-CSRF-Token": csrf}

        logout = client.post("/api/auth/logout", headers=headers)
        assert logout.status_code == 200
        resp = client.get("/api/auth/me", headers=headers)
        assert resp.status_code == 401
