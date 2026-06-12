"""Tests Epic 7 — devis : workflow, expiration dérivée, conversion (TICKET-159/160)."""
from datetime import datetime, timedelta

import pytest

import models


@pytest.fixture()
def sample_tva(db):
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20%")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


def _payload_devis(tiers_id: int, tva_id: int, **overrides) -> dict:
    base = {
        "tiers_id": tiers_id,
        "date_devis": "2026-06-01T00:00:00",
        "date_validite": "2026-07-01T00:00:00",
        "lignes": [
            {"designation": "Conseil", "quantite": 2, "prix_unitaire_ht": 650, "taux_tva_id": tva_id},
        ],
    }
    base.update(overrides)
    return base


def _create_devis(client, auth_headers, sample_tiers, sample_tva, **overrides) -> dict:
    resp = client.post("/api/devis", headers=auth_headers,
                       json=_payload_devis(sample_tiers.id, sample_tva.id, **overrides))
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


class TestDevisCreation:
    def test_numero_format(self, client, auth_headers, sample_tiers, sample_tva):
        data = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        assert data["numero"] == "DEV-20260601-00001"
        assert data["statut"] == "BROUILLON"

    def test_numerotation_sequentielle(self, client, auth_headers, sample_tiers, sample_tva):
        _create_devis(client, auth_headers, sample_tiers, sample_tva)
        data2 = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        assert data2["numero"] == "DEV-20260601-00002"

    def test_totaux_calcules_serveur(self, client, auth_headers, sample_tiers, sample_tva):
        data = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        assert float(data["total_ht"]) == 1300.0
        assert float(data["total_tva"]) == 260.0
        assert float(data["total_ttc"]) == 1560.0

    def test_date_validite_anterieure_refusee(self, client, auth_headers, sample_tiers, sample_tva):
        resp = client.post("/api/devis", headers=auth_headers, json=_payload_devis(
            sample_tiers.id, sample_tva.id, date_validite="2026-05-01T00:00:00",
        ))
        assert resp.status_code == 422

    def test_sans_ligne_refuse(self, client, auth_headers, sample_tiers, sample_tva):
        resp = client.post("/api/devis", headers=auth_headers, json=_payload_devis(
            sample_tiers.id, sample_tva.id, lignes=[],
        ))
        assert resp.status_code == 422


class TestDevisWorkflow:
    def test_envoyer_puis_accepter(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva,
                              date_validite="2099-01-01T00:00:00")
        rid = devis["id"]

        resp = client.post(f"/api/devis/{rid}/envoyer", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["statut"] == "ENVOYE"

        resp = client.post(f"/api/devis/{rid}/accepter", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["statut"] == "ACCEPTE"

    def test_accepter_brouillon_refuse(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        resp = client.post(f"/api/devis/{devis['id']}/accepter", headers=auth_headers)
        assert resp.status_code == 422

    def test_modification_hors_brouillon_refusee(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva,
                              date_validite="2099-01-01T00:00:00")
        client.post(f"/api/devis/{devis['id']}/envoyer", headers=auth_headers)

        resp = client.put(f"/api/devis/{devis['id']}", headers=auth_headers,
                          json={"notes": "interdit"})
        assert resp.status_code == 422

    def test_suppression_hors_brouillon_refusee(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva,
                              date_validite="2099-01-01T00:00:00")
        client.post(f"/api/devis/{devis['id']}/envoyer", headers=auth_headers)

        resp = client.delete(f"/api/devis/{devis['id']}", headers=auth_headers)
        assert resp.status_code == 422

    def test_statut_expire_derive(self, client, auth_headers, db, sample_tiers, sample_tva):
        devis = models.Devis(
            numero="DEV-EXPIRE-00001",
            statut=models.DevisStatut.ENVOYE,
            tiers_id=sample_tiers.id,
            date_devis=datetime(2026, 1, 1),
            date_validite=datetime(2026, 2, 1),  # passée
            user_id=1,
        )
        db.add(devis)
        db.commit()

        resp = client.get(f"/api/devis/{devis.id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["statut"] == "EXPIRE"

        # un devis expiré ne peut plus être accepté
        resp = client.post(f"/api/devis/{devis.id}/accepter", headers=auth_headers)
        assert resp.status_code == 422


class TestDevisConversion:
    def _devis_accepte(self, client, auth_headers, sample_tiers, sample_tva) -> int:
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva,
                              date_validite="2099-01-01T00:00:00")
        client.post(f"/api/devis/{devis['id']}/envoyer", headers=auth_headers)
        client.post(f"/api/devis/{devis['id']}/accepter", headers=auth_headers)
        return devis["id"]

    def test_conversion_cree_facture_brouillon(self, client, auth_headers, sample_tiers, sample_tva):
        devis_id = self._devis_accepte(client, auth_headers, sample_tiers, sample_tva)

        resp = client.post(f"/api/devis/{devis_id}/convertir", headers=auth_headers)
        assert resp.status_code == 200, resp.text
        facture = resp.json()["data"]
        assert facture["statut"] == "BROUILLON"
        assert facture["type"] == "VENTE"
        assert float(facture["total_ttc"]) == 1560.0
        assert facture["reference_externe"].startswith("DEV-")
        assert len(facture["lignes"]) == 1

        # le devis est lié et marqué CONVERTI
        resp = client.get(f"/api/devis/{devis_id}", headers=auth_headers)
        data = resp.json()["data"]
        assert data["statut"] == "CONVERTI"
        assert data["facture_id"] == facture["id"]

    def test_double_conversion_409(self, client, auth_headers, sample_tiers, sample_tva):
        devis_id = self._devis_accepte(client, auth_headers, sample_tiers, sample_tva)
        client.post(f"/api/devis/{devis_id}/convertir", headers=auth_headers)

        resp = client.post(f"/api/devis/{devis_id}/convertir", headers=auth_headers)
        assert resp.status_code == 409

    def test_conversion_non_accepte_422(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        resp = client.post(f"/api/devis/{devis['id']}/convertir", headers=auth_headers)
        assert resp.status_code == 422

    def test_conversion_atomique_rollback(self, client, auth_headers, db, monkeypatch,
                                          sample_tiers, sample_tva):
        devis_id = self._devis_accepte(client, auth_headers, sample_tiers, sample_tva)

        import routers.facturation.factures as factures_module

        def _boom(*args, **kwargs):
            raise RuntimeError("panne simulée")

        monkeypatch.setattr(factures_module, "_next_numero", _boom)
        with pytest.raises(RuntimeError):
            client.post(f"/api/devis/{devis_id}/convertir", headers=auth_headers)
        monkeypatch.undo()

        devis = db.query(models.Devis).filter(models.Devis.id == devis_id).first()
        db.refresh(devis)
        assert devis.statut == models.DevisStatut.ACCEPTE
        assert devis.facture_id is None


class TestDevisPdf:
    def test_pdf_brouillon_refuse(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva)
        resp = client.get(f"/api/devis/{devis['id']}/pdf", headers=auth_headers)
        assert resp.status_code == 422

    def test_pdf_envoye_ok(self, client, auth_headers, sample_tiers, sample_tva):
        devis = _create_devis(client, auth_headers, sample_tiers, sample_tva,
                              date_validite="2099-01-01T00:00:00")
        client.post(f"/api/devis/{devis['id']}/envoyer", headers=auth_headers)

        resp = client.get(f"/api/devis/{devis['id']}/pdf", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content.startswith(b"%PDF")
