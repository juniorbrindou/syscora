"""Tests de gestion des utilisateurs."""
import pytest


class TestUserCRUD:
    def test_list_users_admin_only(self, client, auth_headers, comptable_headers):
        assert client.get("/api/users", headers=auth_headers).status_code == 200
        assert client.get("/api/users", headers=comptable_headers).status_code == 403

    def test_create_user(self, client, auth_headers):
        resp = client.post("/api/users", headers=auth_headers, json={
            "email": "nouveau@syscora.com",
            "full_name": "Nouveau User",
            "password": "Test@1234",
            "role": "comptable",
        })
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["email"] == "nouveau@syscora.com"
        assert data["role"] == "comptable"

    def test_create_user_duplicate_email(self, client, auth_headers, admin_user):
        resp = client.post("/api/users", headers=auth_headers, json={
            "email": admin_user.email,
            "full_name": "Doublon",
            "password": "Test@1234",
            "role": "comptable",
        })
        assert resp.status_code == 400

    def test_update_user(self, client, auth_headers, comptable_user):
        resp = client.put(f"/api/users/{comptable_user.id}", headers=auth_headers, json={
            "full_name": "Nom Modifié",
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["full_name"] == "Nom Modifié"

    def test_reset_user_password(self, client, auth_headers, comptable_user):
        resp = client.put(f"/api/users/{comptable_user.id}/password", headers=auth_headers, json={
            "new_password": "NouveauTest@1234",
        })
        assert resp.status_code == 200

    def test_update_nonexistent_user(self, client, auth_headers):
        resp = client.put("/api/users/99999", headers=auth_headers, json={"full_name": "X"})
        assert resp.status_code == 404
