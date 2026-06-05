"""Tests réouverture période comptable — TICKET-010."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import models
from database import get_db
from main import app
from models import ActionAudit, AuditLog, EcritureGrandLivre


MOTIF_VALIDE = "Correction erreur de clôture prématurée"


@pytest.fixture()
def api_client(db, monkeypatch):
    """Client HTTP sans seed PostgreSQL au démarrage (lifespan)."""
    monkeypatch.setattr("main._seed_db", lambda: None)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(api_client, admin_user, db):
    admin_user.is_email_verified = True
    db.commit()
    resp = api_client.post(
        "/api/auth/login",
        json={"email": admin_user.email, "password": "Admin@2024"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture()
def comptable_headers(api_client, comptable_user, db):
    comptable_user.is_email_verified = True
    db.commit()
    resp = api_client.post(
        "/api/auth/login",
        json={"email": comptable_user.email, "password": "Test@1234"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture()
def periode_q1(db):
    p = models.PeriodeComptable(
        libelle="T1 2026",
        exercice=2026,
        mois_debut=1,
        mois_fin=3,
        is_closed=False,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture()
def periode_q2(db):
    p = models.PeriodeComptable(
        libelle="T2 2026",
        exercice=2026,
        mois_debut=4,
        mois_fin=6,
        is_closed=False,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture()
def compte_banque(db, sample_classe):
    compte = models.CompteGeneral(
        numero="512000",
        libelle="Banque",
        type=models.TypeCompteGeneral.ACTIF,
        classe_id=sample_classe.id,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


@pytest.fixture()
def ecriture_q1(db, sample_journal, sample_compte_general, compte_banque, admin_user):
    ecriture = EcritureGrandLivre(
        reference="GL-OD-202601-001",
        date_ecriture=datetime(2026, 2, 15, tzinfo=timezone.utc),
        libelle="Écriture test T1",
        journal_id=sample_journal.id,
        user_id=admin_user.id,
        is_locked=False,
    )
    db.add(ecriture)
    db.flush()
    db.add(models.LigneEcriture(
        ecriture_id=ecriture.id,
        compte_id=sample_compte_general.id,
        debit=1000,
        credit=0,
    ))
    db.add(models.LigneEcriture(
        ecriture_id=ecriture.id,
        compte_id=compte_banque.id,
        debit=0,
        credit=1000,
    ))
    db.commit()
    db.refresh(ecriture)
    return ecriture


def _gl_payload(journal_id, compte_id_1, compte_id_2, date="2026-02-20T00:00:00Z"):
    return {
        "date_ecriture": date,
        "libelle": "Nouvelle écriture après réouverture",
        "journal_id": journal_id,
        "lignes": [
            {"compte_id": compte_id_1, "debit": 500.00, "credit": 0},
            {"compte_id": compte_id_2, "debit": 0, "credit": 500.00},
        ],
    }


class TestReouverturePeriode:
    def test_cycle_cloturer_reouvrir_saisie(
        self, api_client, auth_headers, periode_q1, ecriture_q1,
        sample_journal, sample_compte_general, compte_banque, db,
    ):
        resp = api_client.patch(f"/api/periodes/{periode_q1.id}/cloturer", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["is_closed"] is True

        db.refresh(ecriture_q1)
        assert ecriture_q1.is_locked is True

        resp = api_client.post(
            "/api/grand-livre",
            headers=auth_headers,
            json=_gl_payload(sample_journal.id, sample_compte_general.id, compte_banque.id),
        )
        assert resp.status_code == 400

        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=auth_headers,
            json={"motif": MOTIF_VALIDE},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["is_closed"] is False
        assert body["data"]["closed_at"] is None
        assert body["data"]["closed_by_id"] is None
        assert "déverrouillée" in body["message"]

        db.refresh(ecriture_q1)
        assert ecriture_q1.is_locked is False

        resp = api_client.post(
            "/api/grand-livre",
            headers=auth_headers,
            json=_gl_payload(sample_journal.id, sample_compte_general.id, compte_banque.id),
        )
        assert resp.status_code == 201

    def test_reouvrir_periode_deja_ouverte(self, api_client, auth_headers, periode_q1):
        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=auth_headers,
            json={"motif": MOTIF_VALIDE},
        )
        assert resp.status_code == 400
        assert resp.json()["message"] == "Période déjà ouverte"

    def test_reouvrir_sans_motif_valide(self, api_client, auth_headers, periode_q1, db):
        periode_q1.is_closed = True
        periode_q1.closed_at = datetime.now(timezone.utc)
        db.commit()

        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=auth_headers,
            json={"motif": "court"},
        )
        assert resp.status_code == 422

    def test_reouvrir_si_periode_suivante_cloturee(
        self, api_client, auth_headers, periode_q1, periode_q2,
    ):
        api_client.patch(f"/api/periodes/{periode_q1.id}/cloturer", headers=auth_headers)
        api_client.patch(f"/api/periodes/{periode_q2.id}/cloturer", headers=auth_headers)

        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=auth_headers,
            json={"motif": MOTIF_VALIDE},
        )
        assert resp.status_code == 400
        assert "T2 2026" in resp.json()["message"]

    def test_reouvrir_audit_log(
        self, api_client, auth_headers, periode_q1, ecriture_q1, db, admin_user,
    ):
        api_client.patch(f"/api/periodes/{periode_q1.id}/cloturer", headers=auth_headers)

        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=auth_headers,
            json={"motif": MOTIF_VALIDE},
        )
        assert resp.status_code == 200

        entry = (
            db.query(AuditLog)
            .filter(
                AuditLog.resource_type == "PeriodeComptable",
                AuditLog.resource_id == str(periode_q1.id),
                AuditLog.action == ActionAudit.UPDATE,
            )
            .order_by(AuditLog.id.desc())
            .first()
        )
        assert entry is not None
        assert MOTIF_VALIDE in entry.details
        assert "Réouverture" in entry.details
        assert entry.user_id == admin_user.id

    def test_reouvrir_permission_requise(self, api_client, comptable_headers, periode_q1, db):
        periode_q1.is_closed = True
        periode_q1.closed_at = datetime.now(timezone.utc)
        db.commit()

        resp = api_client.patch(
            f"/api/periodes/{periode_q1.id}/reouvrir",
            headers=comptable_headers,
            json={"motif": MOTIF_VALIDE},
        )
        assert resp.status_code == 403
