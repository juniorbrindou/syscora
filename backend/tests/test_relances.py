"""Tests TICKET-127 — relances clients email."""
from datetime import datetime, timedelta, timezone

import pytest

import models
import relance_service
from email_service import EmailSendError


@pytest.fixture()
def tiers_avec_email(db):
    tiers = models.Tiers(
        code="CLI-REL",
        raison_sociale="Client Relance SARL",
        type=models.TypeTiers.CLIENT,
        email="client@example.com",
    )
    db.add(tiers)
    db.commit()
    db.refresh(tiers)
    return tiers


@pytest.fixture()
def facture_en_retard(db, tiers_avec_email, admin_user):
    facture = models.Facture(
        numero="VT-20260101-00001",
        type="VENTE",
        statut="EMISE",
        tiers_id=tiers_avec_email.id,
        date_facture=datetime(2026, 1, 1, tzinfo=timezone.utc),
        date_echeance=datetime.now(timezone.utc) - timedelta(days=30),
        total_ht=1000,
        total_tva=200,
        total_ttc=1200,
        user_id=admin_user.id,
    )
    db.add(facture)
    db.commit()
    db.refresh(facture)
    return facture


@pytest.fixture()
def mock_smtp_ok(monkeypatch):
    sent = []

    def fake_send(to_email, subject, body):
        sent.append({"to": to_email, "subject": subject, "body": body})

    monkeypatch.setattr(relance_service, "send_email", fake_send)
    return sent


@pytest.fixture()
def mock_smtp_ko(monkeypatch):
    def fake_send(to_email, subject, body):
        raise EmailSendError("SMTP indisponible")

    monkeypatch.setattr(relance_service, "send_email", fake_send)


class TestFacturesEnRetard:
    def test_liste_factures_en_retard(self, api_client, auth_headers, facture_en_retard):
        resp = api_client.get("/api/relances/factures-en-retard", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) == 1
        info = data[0]
        assert info["numero"] == "VT-20260101-00001"
        assert info["tiers_email"] == "client@example.com"
        assert info["jours_retard"] >= 29
        assert info["nb_relances_anterieures"] == 0

    def test_filtre_jours_retard(self, api_client, auth_headers, facture_en_retard):
        resp = api_client.get("/api/relances/factures-en-retard?jours_retard=60", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_facture_payee_exclue(self, api_client, auth_headers, facture_en_retard, db):
        facture_en_retard.statut = "PAYEE"
        db.commit()
        resp = api_client.get("/api/relances/factures-en-retard", headers=auth_headers)
        assert resp.json()["data"] == []


class TestEnvoiRelance:
    def test_relance_envoyee(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok, db):
        resp = api_client.post(
            "/api/relances",
            headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["statut"] == "ENVOYEE"
        assert data["niveau"] == 1
        assert data["email_destinataire"] == "client@example.com"
        assert "VT-20260101-00001" in data["objet_email"]

        assert len(mock_smtp_ok) == 1
        assert mock_smtp_ok[0]["to"] == "client@example.com"

    def test_relance_echec_tracee(self, api_client, auth_headers, facture_en_retard, mock_smtp_ko, db):
        resp = api_client.post(
            "/api/relances",
            headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 2},
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["statut"] == "ECHEC"

        relance = db.query(models.RelanceClient).first()
        assert relance.statut == models.RelanceStatut.ECHEC

    def test_facture_inexistante_404(self, api_client, auth_headers, mock_smtp_ok):
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": 99999, "niveau": 1},
        )
        assert resp.status_code == 404

    def test_facture_non_emise_400(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok, db):
        facture_en_retard.statut = "PAYEE"
        db.commit()
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        assert resp.status_code == 400

    def test_niveau_plafonne_a_3(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok):
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 7},
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["niveau"] == 3

    def test_sans_email_tiers_422(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok, db):
        tiers = db.query(models.Tiers).filter(models.Tiers.id == facture_en_retard.tiers_id).first()
        tiers.email = None
        db.commit()
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        assert resp.status_code == 422


class TestHistoriqueEtTemplates:
    def test_historique_par_tiers(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok):
        api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 2},
        )
        resp = api_client.get(
            f"/api/relances/tiers/{facture_en_retard.tiers_id}", headers=auth_headers,
        )
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 2

    def test_nb_relances_anterieures_incremente(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok):
        api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        resp = api_client.get("/api/relances/factures-en-retard", headers=auth_headers)
        assert resp.json()["data"][0]["nb_relances_anterieures"] == 1

    def test_templates_3_niveaux(self, api_client, auth_headers):
        resp = api_client.get("/api/relances/templates", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert set(data["templates"].keys()) == {"1", "2", "3"}
        assert "Rappel amiable" in data["templates"]["1"]["objet"]
        assert "Mise en demeure" in data["templates"]["3"]["objet"]
        assert "smtp_configured" in data

    def test_liste_filtre_statut(self, api_client, auth_headers, facture_en_retard, mock_smtp_ok):
        api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_en_retard.id, "niveau": 1},
        )
        resp = api_client.get("/api/relances?statut=ENVOYEE", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 1
        resp = api_client.get("/api/relances?statut=ECHEC", headers=auth_headers)
        assert resp.json()["data"] == []
