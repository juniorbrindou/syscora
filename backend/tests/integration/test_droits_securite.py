"""Intégration — scénario 9 (rôles, permissions, authentification, CSRF)."""
import pytest

import models


class TestMatriceRoles:
    """Même requête, trois rôles : seuls les droits attendus passent."""

    @pytest.mark.parametrize("methode,url,attendu_comptable,attendu_manager", [
        ("GET", "/api/factures", 200, 200),
        ("GET", "/api/grand-livre", 200, 200),
        ("GET", "/api/users", 403, 403),
        ("GET", "/api/audit-logs", 403, 403),
        ("GET", "/api/rapports/balance?exercice=2026", 200, 200),
    ])
    def test_lecture(self, client, comptable_headers, auth_headers, db, admin_user, comptable_user, methode, url, attendu_comptable, attendu_manager):
        assert client.request(methode, url, headers=auth_headers).status_code in (200, 422)
        assert client.request(methode, url, headers=comptable_headers).status_code == attendu_comptable

    def test_manager_ne_peut_pas_ecrire_au_grand_livre(self, client, db):
        from tests.conftest import hash_password  # noqa
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        from auth import ALGORITHM, SECRET_KEY, hash_password as hp
        m = models.User(email="mgr@yopmail.com", full_name="Manager", hashed_password=hp("Test@1234"),
                        role=models.RoleEnum.MANAGER, is_active=True, is_email_verified=True)
        db.add(m); db.commit(); db.refresh(m)
        tok = jwt.encode({"sub": str(m.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=30), "type": "access"}, SECRET_KEY, algorithm=ALGORITHM)
        h = {"Authorization": f"Bearer {tok}"}
        r = client.post("/api/grand-livre", headers=h, json={"date_ecriture": "2026-01-01T00:00:00Z", "libelle": "x", "journal_id": 1, "lignes": [{"compte_id": 1, "debit": 1}, {"compte_id": 2, "credit": 1}]})
        assert r.status_code == 403

    def test_manager_ne_peut_pas_lettrer(self, client, db):
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        from auth import ALGORITHM, SECRET_KEY, hash_password as hp
        m = models.User(email="mgr2@yopmail.com", full_name="Manager", hashed_password=hp("Test@1234"),
                        role=models.RoleEnum.MANAGER, is_active=True, is_email_verified=True)
        db.add(m); db.commit(); db.refresh(m)
        tok = jwt.encode({"sub": str(m.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=30), "type": "access"}, SECRET_KEY, algorithm=ALGORITHM)
        r = client.post("/api/lettrage", headers={"Authorization": f"Bearer {tok}"}, json={"compte_id": 1, "ligne_ids": [1, 2]})
        assert r.status_code == 403

    def test_comptable_ne_cree_pas_d_utilisateur(self, client, comptable_headers, comptable_user):
        r = client.post("/api/users", headers=comptable_headers, json={"email": "x@yopmail.com", "full_name": "X", "password": "Test@12345", "role": "admin"})
        assert r.status_code == 403

    def test_comptable_ne_supprime_pas_une_facture(self, client, comptable_headers, comptable_user):
        assert client.delete("/api/factures/1", headers=comptable_headers).status_code in (403, 404, 405)


class TestSurchargePermissions:
    def test_retrait_puis_octroi_d_une_permission(self, client, auth_headers, comptable_headers, comptable_user, admin_user):
        uid = comptable_user.id
        assert client.get("/api/factures", headers=comptable_headers).status_code == 200

        r = client.put(f"/api/users/{uid}/permissions", headers=auth_headers,
                       json={"overrides": [{"permission": "factures.read", "granted": False}]})
        assert r.status_code == 200, r.text
        assert client.get("/api/factures", headers=comptable_headers).status_code == 403

        r = client.put(f"/api/users/{uid}/permissions", headers=auth_headers, json={"overrides": []})
        assert r.status_code == 200
        assert client.get("/api/factures", headers=comptable_headers).status_code == 200


class TestAuthentification:
    @pytest.mark.parametrize("url", ["/api/factures", "/api/grand-livre", "/api/users", "/api/rapports/balance?exercice=2026", "/api/dashboard/kpis"])
    def test_routes_protegees(self, client, url):
        assert client.get(url).status_code == 401

    def test_jeton_invalide(self, client):
        assert client.get("/api/factures", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401

    def test_jeton_expire(self, client, admin_user):
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        from auth import ALGORITHM, SECRET_KEY
        tok = jwt.encode({"sub": str(admin_user.id), "exp": datetime.now(timezone.utc) - timedelta(minutes=1), "type": "access"}, SECRET_KEY, algorithm=ALGORITHM)
        assert client.get("/api/factures", headers={"Authorization": f"Bearer {tok}"}).status_code == 401

    def test_login_limite_les_tentatives(self, client, admin_user):
        codes = [client.post("/api/auth/login", json={"email": admin_user.email, "password": "mauvais"}).status_code for _ in range(15)]
        assert 429 in codes

    def test_utilisateur_desactive_refuse(self, client, db, comptable_user, comptable_headers):
        comptable_user.is_active = False
        db.commit()
        assert client.get("/api/factures", headers=comptable_headers).status_code in (401, 403)


class TestCSRF:
    def test_post_cookie_sans_entete_csrf_refuse(self, client, admin_token, admin_user):
        client.cookies.set("access_token", admin_token)
        client.cookies.set("csrf_token", "abc")
        r = client.post("/api/grand-livre", json={})
        assert r.status_code == 403
        client.cookies.clear()
