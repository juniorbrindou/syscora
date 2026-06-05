"""Tests de gestion des utilisateurs."""
import pytest
import models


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


class TestRoleEscalationPrevention:
    def test_admin_can_change_role(self, client, auth_headers, comptable_user):
        resp = client.put(f"/api/users/{comptable_user.id}", headers=auth_headers, json={"role": "manager"})
        assert resp.status_code == 200
        assert resp.json()["data"]["role"] == "manager"

    def test_non_admin_with_users_write_cannot_change_role(self, client, db, comptable_user, comptable_token):
        db.add(models.UserPermission(user_id=comptable_user.id, permission="users.write", granted=True))
        db.flush()
        headers = {"Authorization": f"Bearer {comptable_token}"}
        resp = client.put(f"/api/users/{comptable_user.id}", headers=headers, json={"role": "admin"})
        assert resp.status_code == 403


class TestPermissionEscalationPrevention:
    def _grant_users_write(self, db, user_id: int):
        db.add(models.UserPermission(user_id=user_id, permission="users.write", granted=True))
        db.flush()

    def test_cannot_modify_own_permissions(self, client, auth_headers, admin_user):
        resp = client.put(
            f"/api/users/{admin_user.id}/permissions",
            headers=auth_headers,
            json={"overrides": []},
        )
        assert resp.status_code == 403

    def test_cannot_modify_admin_permissions(self, client, db, admin_user, comptable_user, comptable_token):
        self._grant_users_write(db, comptable_user.id)
        headers = {"Authorization": f"Bearer {comptable_token}"}
        resp = client.put(
            f"/api/users/{admin_user.id}/permissions",
            headers=headers,
            json={"overrides": []},
        )
        assert resp.status_code == 403

    def test_cannot_grant_unpossessed_permission(self, client, db, comptable_user, admin_user, comptable_token):
        # Comptable reçoit USERS_WRITE mais pas AUDIT_READ
        self._grant_users_write(db, comptable_user.id)
        # Crée une cible non-admin
        target = models.User(
            email="target_perm@syscora.com",
            full_name="Target",
            hashed_password="x",
            role=models.RoleEnum.MANAGER,
            is_active=True,
            is_email_verified=True,
        )
        db.add(target)
        db.flush()
        headers = {"Authorization": f"Bearer {comptable_token}"}
        # Tente d'octroyer AUDIT_READ que le comptable ne possède pas
        resp = client.put(
            f"/api/users/{target.id}/permissions",
            headers=headers,
            json={"overrides": [{"permission": "audit.read", "granted": True}]},
        )
        assert resp.status_code == 403

    def test_can_grant_possessed_permission(self, client, db, comptable_user, comptable_token):
        # Comptable avec USERS_WRITE peut octroyer une permission qu'il possède déjà
        self._grant_users_write(db, comptable_user.id)
        target = models.User(
            email="target_ok@syscora.com",
            full_name="Target OK",
            hashed_password="x",
            role=models.RoleEnum.MANAGER,
            is_active=True,
            is_email_verified=True,
        )
        db.add(target)
        db.flush()
        headers = {"Authorization": f"Bearer {comptable_token}"}
        # ECRITURES_READ est dans les permissions du comptable
        resp = client.put(
            f"/api/users/{target.id}/permissions",
            headers=headers,
            json={"overrides": [{"permission": "ecritures.read", "granted": True}]},
        )
        assert resp.status_code == 200
