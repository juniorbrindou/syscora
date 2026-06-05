"""Tests du journal d'audit transversal."""
from decimal import Decimal
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from database import get_db
from main import app
from models import ActionAudit, AuditLog, CompteGeneral, Journal, TauxTVA, TypeCompteGeneral, TypeJournal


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
def verified_admin(db, admin_user):
    admin_user.is_email_verified = True
    db.commit()
    db.refresh(admin_user)
    return admin_user


@pytest.fixture()
def verified_auth_headers(api_client, verified_admin):
    resp = api_client.post(
        "/api/auth/login",
        json={"email": verified_admin.email, "password": "Admin@2024"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture()
def taux_tva_zero(db):
    tva = TauxTVA(taux=0.0, libelle="Hors TVA")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def journal_vte(db):
    j = Journal(code="VTE", libelle="Ventes", type=TypeJournal.VENTES)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@pytest.fixture()
def comptes_facturation(db, sample_classe):
    comptes = []
    for numero, libelle, typ in [
        ("411000", "Clients", TypeCompteGeneral.ACTIF),
        ("706000", "Prestations", TypeCompteGeneral.PRODUIT),
        ("445700", "TVA collectée", TypeCompteGeneral.PASSIF),
    ]:
        c = CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=sample_classe.id)
        db.add(c)
        comptes.append(c)
    db.commit()
    for c in comptes:
        db.refresh(c)
    return comptes


class TestAuditLogin:
    def test_login_creates_audit_log(self, api_client, verified_admin, db):
        resp = api_client.post(
            "/api/auth/login",
            json={"email": verified_admin.email, "password": "Admin@2024"},
        )
        assert resp.status_code == 200

        db.expire_all()
        logs = (
            db.query(AuditLog)
            .filter(
                AuditLog.user_id == verified_admin.id,
                AuditLog.action == ActionAudit.LOGIN,
            )
            .all()
        )
        assert len(logs) >= 1
        assert logs[-1].resource_type == "User"
        assert logs[-1].resource_id == str(verified_admin.id)


class TestAuditFacture:
    def test_emettre_facture_creates_audit_log(
        self,
        api_client,
        verified_auth_headers,
        verified_admin,
        sample_tiers,
        taux_tva_zero,
        journal_vte,
        comptes_facturation,
        db,
    ):
        create_resp = api_client.post(
            "/api/factures",
            headers=verified_auth_headers,
            json={
                "tiers_id": sample_tiers.id,
                "type": "VENTE",
                "date_facture": "2026-03-15T00:00:00Z",
                "lignes": [
                    {
                        "designation": "Prestation test",
                        "quantite": "1",
                        "prix_unitaire_ht": "500",
                        "taux_tva_id": taux_tva_zero.id,
                    }
                ],
            },
        )
        assert create_resp.status_code == 201
        facture_id = create_resp.json()["data"]["id"]

        emettre_resp = api_client.patch(
            f"/api/factures/{facture_id}/emettre",
            headers=verified_auth_headers,
        )
        assert emettre_resp.status_code == 200

        db.expire_all()
        log = (
            db.query(AuditLog)
            .filter(
                AuditLog.resource_type == "Facture",
                AuditLog.resource_id == str(facture_id),
                AuditLog.action == ActionAudit.UPDATE,
            )
            .first()
        )
        assert log is not None
        assert log.user_id == verified_admin.id
        assert "Émission" in (log.details or "")


class TestAuditList:
    def test_audit_logs_filter_by_resource_type(
        self,
        api_client,
        verified_auth_headers,
        verified_admin,
        sample_tiers,
        taux_tva_zero,
        journal_vte,
        comptes_facturation,
    ):
        api_client.post(
            "/api/auth/login",
            json={"email": verified_admin.email, "password": "Admin@2024"},
        )
        api_client.post(
            "/api/factures",
            headers=verified_auth_headers,
            json={
                "tiers_id": sample_tiers.id,
                "type": "VENTE",
                "date_facture": "2026-04-01T00:00:00Z",
                "lignes": [
                    {
                        "designation": "Service",
                        "quantite": "1",
                        "prix_unitaire_ht": "100",
                        "taux_tva_id": taux_tva_zero.id,
                    }
                ],
            },
        )

        resp = api_client.get(
            "/api/audit-logs?resource_type=Facture",
            headers=verified_auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) >= 1
        assert all(item["resource_type"] == "Facture" for item in data)
        assert data[0]["user_email"] == verified_admin.email


class TestAuditTransaction:
    def test_log_audit_rollback_on_failure(self, db, verified_admin):
        from audit_service import log_audit

        log_audit(
            db,
            user_id=verified_admin.id,
            action=ActionAudit.CREATE,
            resource_type="TestRollback",
            resource_id="1",
            details="test rollback",
        )
        db.rollback()

        count = (
            db.query(AuditLog)
            .filter(AuditLog.resource_type == "TestRollback")
            .count()
        )
        assert count == 0
