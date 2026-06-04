"""Tests d'authentification."""
import pytest


class TestLogin:
    def test_login_success(self, client, admin_user):
        resp = client.post("/api/auth/login", json={
            "email": admin_user.email,
            "password": "Admin@2024",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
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
        from models import User, RoleEnum
        from auth import hash_password
        user = User(
            email="inactif@syscora.com",
            full_name="Inactif",
            hashed_password=hash_password("Test@1234"),
            role=RoleEnum.COMPTABLE,
            is_active=False,
        )
        db.add(user)
        db.commit()
        resp = client.post("/api/auth/login", json={"email": "inactif@syscora.com", "password": "Test@1234"})
        assert resp.status_code == 403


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
        token = login.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        logout = client.post("/api/auth/logout", headers=headers)
        assert logout.status_code == 200
        resp = client.get("/api/auth/me", headers=headers)
        assert resp.status_code == 401
