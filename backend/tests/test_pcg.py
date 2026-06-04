"""Tests Plan Comptable Général."""
import pytest


class TestPCG:
    def test_list_classes(self, client, auth_headers, sample_classe):
        resp = client.get("/api/pcg/classes", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_list_comptes_generaux(self, client, auth_headers, sample_compte_general):
        resp = client.get("/api/pcg/comptes", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_create_compte_general(self, client, auth_headers, sample_classe):
        resp = client.post("/api/pcg/comptes", headers=auth_headers, json={
            "numero": "641001",
            "libelle": "Salaires bruts",
            "type": "CHARGE",
            "classe_id": sample_classe.id,
        })
        assert resp.status_code == 201
        assert resp.json()["data"]["numero"] == "641001"

    def test_create_compte_general_duplicate(self, client, auth_headers, sample_compte_general, sample_classe):
        resp = client.post("/api/pcg/comptes", headers=auth_headers, json={
            "numero": sample_compte_general.numero,
            "libelle": "Doublon",
            "type": "CHARGE",
            "classe_id": sample_classe.id,
        })
        assert resp.status_code == 400

    def test_list_taux_tva(self, client, auth_headers, db):
        from models import TauxTVA
        db.add(TauxTVA(taux=20.0, libelle="TVA 20%"))
        db.commit()
        resp = client.get("/api/pcg/tva", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_filter_comptes_by_classe(self, client, auth_headers, sample_compte_general, sample_classe):
        resp = client.get(f"/api/pcg/comptes?classe_id={sample_classe.id}", headers=auth_headers)
        assert resp.status_code == 200
        for c in resp.json()["data"]:
            assert c["classe_id"] == sample_classe.id

    def test_search_comptes(self, client, auth_headers, sample_compte_general):
        resp = client.get(f"/api/pcg/comptes?search={sample_compte_general.numero[:3]}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1
