"""Tests Tiers (clients & fournisseurs)."""
import pytest


class TestTiers:
    def test_create_client(self, client, auth_headers):
        resp = client.post("/api/tiers", headers=auth_headers, json={
            "code": "CLI-TEST-001",
            "raison_sociale": "Client Test SA",
            "type": "CLIENT",
            "email": "client@test.com",
        })
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["type"] == "CLIENT"
        assert data["code"] == "CLI-TEST-001"

    def test_create_fournisseur(self, client, auth_headers):
        resp = client.post("/api/tiers", headers=auth_headers, json={
            "code": "FOU-TEST-001",
            "raison_sociale": "Fournisseur Test SARL",
            "type": "FOURNISSEUR",
        })
        assert resp.status_code == 201

    def test_create_duplicate_code(self, client, auth_headers, sample_tiers):
        resp = client.post("/api/tiers", headers=auth_headers, json={
            "code": sample_tiers.code,
            "raison_sociale": "Doublon",
            "type": "CLIENT",
        })
        assert resp.status_code == 400

    def test_siret_invalide(self, client, auth_headers):
        resp = client.post("/api/tiers", headers=auth_headers, json={
            "code": "CLI-SIRET",
            "raison_sociale": "SIRET invalide",
            "type": "CLIENT",
            "siret": "123",
        })
        assert resp.status_code == 422

    def test_siret_valide(self, client, auth_headers):
        resp = client.post("/api/tiers", headers=auth_headers, json={
            "code": "CLI-SIRET-OK",
            "raison_sociale": "SIRET valide",
            "type": "CLIENT",
            "siret": "12345678901234",
        })
        assert resp.status_code == 201

    def test_list_tiers(self, client, auth_headers, sample_tiers):
        resp = client.get("/api/tiers", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_filter_by_type(self, client, auth_headers, sample_tiers):
        resp = client.get("/api/tiers?type=CLIENT", headers=auth_headers)
        assert resp.status_code == 200
        for t in resp.json()["data"]:
            assert t["type"] == "CLIENT"

    def test_update_tiers(self, client, auth_headers, sample_tiers):
        resp = client.put(f"/api/tiers/{sample_tiers.id}", headers=auth_headers, json={
            "raison_sociale": "Client Test SA Modifié",
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["raison_sociale"] == "Client Test SA Modifié"

    def test_get_tiers_not_found(self, client, auth_headers):
        assert client.get("/api/tiers/99999", headers=auth_headers).status_code == 404
