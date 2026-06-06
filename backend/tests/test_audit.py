"""Tests du journal d'audit transversal."""
from decimal import Decimal
from datetime import datetime, timezone

import pytest

from models import ActionAudit, AuditLog, ClasseComptable, CompteGeneral, Journal, TauxTVA, TypeCompteGeneral, TypeJournal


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
def comptes_facturation(db):
    classe_tiers = ClasseComptable(numero=4, libelle="Comptes de tiers")
    classe_produit = ClasseComptable(numero=7, libelle="Comptes de produits")
    db.add(classe_tiers)
    db.add(classe_produit)
    db.flush()
    comptes = []
    for numero, libelle, typ, classe_id in [
        ("411000", "Clients", TypeCompteGeneral.ACTIF, classe_tiers.id),
        ("706000", "Prestations", TypeCompteGeneral.PRODUIT, classe_produit.id),
        ("445700", "TVA collectée", TypeCompteGeneral.PASSIF, classe_tiers.id),
    ]:
        c = CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=classe_id)
        db.add(c)
        comptes.append(c)
    db.commit()
    for c in comptes:
        db.refresh(c)
    return comptes


class TestAuditLogin:
    def test_login_creates_audit_log(self, api_client, admin_user, db):
        resp = api_client.post(
            "/api/auth/login",
            json={"email": admin_user.email, "password": "Admin@2024"},
        )
        assert resp.status_code == 200

        db.expire_all()
        logs = (
            db.query(AuditLog)
            .filter(
                AuditLog.user_id == admin_user.id,
                AuditLog.action == ActionAudit.LOGIN,
            )
            .all()
        )
        assert len(logs) >= 1
        assert logs[-1].resource_type == "User"
        assert logs[-1].resource_id == str(admin_user.id)


class TestAuditFacture:
    def test_emettre_facture_creates_audit_log(
        self,
        api_client,
        auth_headers,
        admin_user,
        sample_tiers,
        taux_tva_zero,
        journal_vte,
        comptes_facturation,
        db,
    ):
        create_resp = api_client.post(
            "/api/factures",
            headers=auth_headers,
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
            headers=auth_headers,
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
        assert log.user_id == admin_user.id
        assert "Émission" in (log.details or "")


class TestAuditList:
    def test_audit_logs_filter_by_resource_type(
        self,
        api_client,
        auth_headers,
        admin_user,
        sample_tiers,
        taux_tva_zero,
        journal_vte,
        comptes_facturation,
    ):
        tiers_id = sample_tiers.id
        taux_id = taux_tva_zero.id
        api_client.post(
            "/api/auth/login",
            json={"email": admin_user.email, "password": "Admin@2024"},
        )
        api_client.post(
            "/api/factures",
            headers=auth_headers,
            json={
                "tiers_id": tiers_id,
                "type": "VENTE",
                "date_facture": "2026-04-01T00:00:00Z",
                "lignes": [
                    {
                        "designation": "Service",
                        "quantite": "1",
                        "prix_unitaire_ht": "100",
                        "taux_tva_id": taux_id,
                    }
                ],
            },
        )

        resp = api_client.get(
            "/api/audit-logs?resource_type=Facture",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) >= 1
        assert all(item["resource_type"] == "Facture" for item in data)
        assert data[0]["user_email"] == admin_user.email


class TestAuditTransaction:
    def test_log_audit_rollback_on_failure(self, db, admin_user):
        from audit_service import log_audit

        log_audit(
            db,
            user_id=admin_user.id,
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
