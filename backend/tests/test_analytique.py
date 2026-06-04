"""Tests comptabilité analytique (comptes, axes, écritures)."""
import pytest
from datetime import datetime, timezone


class TestComptesAnalytiques:
    def test_list_comptes(self, client, auth_headers, sample_compte_analytique):
        resp = client.get("/api/comptes", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_create_compte(self, client, auth_headers):
        resp = client.post("/api/comptes", headers=auth_headers, json={
            "code": "706001",
            "libelle": "Prestations IT",
            "type": "PRODUIT",
        })
        assert resp.status_code == 201
        assert resp.json()["data"]["code"] == "706001"

    def test_create_compte_duplicate(self, client, auth_headers, sample_compte_analytique):
        resp = client.post("/api/comptes", headers=auth_headers, json={
            "code": sample_compte_analytique.code,
            "libelle": "Doublon",
            "type": "CHARGE",
        })
        assert resp.status_code == 400

    def test_update_compte(self, client, auth_headers, sample_compte_analytique):
        resp = client.put(f"/api/comptes/{sample_compte_analytique.id}", headers=auth_headers, json={
            "libelle": "Libellé modifié",
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["libelle"] == "Libellé modifié"

    def test_get_compte(self, client, auth_headers, sample_compte_analytique):
        resp = client.get(f"/api/comptes/{sample_compte_analytique.id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["id"] == sample_compte_analytique.id

    def test_get_compte_not_found(self, client, auth_headers):
        assert client.get("/api/comptes/99999", headers=auth_headers).status_code == 404


class TestAxesAnalytiques:
    def test_list_axes(self, client, auth_headers, sample_axe):
        resp = client.get("/api/axes", headers=auth_headers)
        assert resp.status_code == 200

    def test_create_axe(self, client, auth_headers):
        resp = client.post("/api/axes", headers=auth_headers, json={
            "code": "DEPT-FINANCE",
            "libelle": "Direction Financière",
            "type": "DEPARTEMENT",
        })
        assert resp.status_code == 201

    def test_create_axe_duplicate(self, client, auth_headers, sample_axe):
        resp = client.post("/api/axes", headers=auth_headers, json={
            "code": sample_axe.code,
            "libelle": "Doublon",
            "type": "PROJET",
        })
        assert resp.status_code == 400


class TestEcrituresAnalytiques:
    def test_create_ecriture(self, client, auth_headers, sample_compte_analytique, sample_axe):
        resp = client.post("/api/ecritures", headers=auth_headers, json={
            "date_ecriture": "2026-01-15T00:00:00Z",
            "libelle": "Test écriture",
            "montant": 1500.00,
            "sens": "DEBIT",
            "devise": "EUR",
            "compte_id": sample_compte_analytique.id,
            "axe_id": sample_axe.id,
        })
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["montant"] == 1500.00
        assert data["reference"].startswith("ECR-")

    def test_create_ecriture_montant_zero(self, client, auth_headers, sample_compte_analytique, sample_axe):
        resp = client.post("/api/ecritures", headers=auth_headers, json={
            "date_ecriture": "2026-01-15T00:00:00Z",
            "libelle": "Montant nul",
            "montant": 0,
            "sens": "DEBIT",
            "devise": "EUR",
            "compte_id": sample_compte_analytique.id,
            "axe_id": sample_axe.id,
        })
        assert resp.status_code == 422

    def test_create_ecriture_devise_invalide(self, client, auth_headers, sample_compte_analytique, sample_axe):
        resp = client.post("/api/ecritures", headers=auth_headers, json={
            "date_ecriture": "2026-01-15T00:00:00Z",
            "libelle": "Devise invalide",
            "montant": 100.00,
            "sens": "DEBIT",
            "devise": "EU",
            "compte_id": sample_compte_analytique.id,
            "axe_id": sample_axe.id,
        })
        assert resp.status_code == 422

    def test_list_ecritures(self, client, auth_headers, sample_compte_analytique, sample_axe):
        client.post("/api/ecritures", headers=auth_headers, json={
            "date_ecriture": "2026-02-01T00:00:00Z",
            "libelle": "Écriture liste",
            "montant": 500.00,
            "sens": "CREDIT",
            "devise": "EUR",
            "compte_id": sample_compte_analytique.id,
            "axe_id": sample_axe.id,
        })
        resp = client.get("/api/ecritures", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_reference_autoformat(self, client, auth_headers, sample_compte_analytique, sample_axe):
        resp = client.post("/api/ecritures", headers=auth_headers, json={
            "date_ecriture": "2026-03-20T00:00:00Z",
            "libelle": "Format ref",
            "montant": 250.00,
            "sens": "DEBIT",
            "devise": "EUR",
            "compte_id": sample_compte_analytique.id,
            "axe_id": sample_axe.id,
        })
        assert resp.status_code == 201
        ref = resp.json()["data"]["reference"]
        assert "20260320" in ref
