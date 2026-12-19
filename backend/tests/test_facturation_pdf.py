"""Tests export PDF des factures."""
from datetime import datetime, timezone
from decimal import Decimal

import pytest


@pytest.fixture()
def taux_tva_20(db):
    from models import TauxTVA
    tva = TauxTVA(taux=20.0, libelle="TVA 20 %")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def taux_tva_zero(db):
    from models import TauxTVA
    tva = TauxTVA(taux=0.0, libelle="Hors TVA")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def facture_emise_2_lignes(db, sample_tiers, taux_tva_20, taux_tva_zero, admin_user):
    """Facture VENTE émise avec 2 lignes (accents dans les libellés)."""
    from models import Facture, LigneFacture

    facture = Facture(
        numero="F-VTE-2026-0001",
        type="VENTE",
        statut="EMISE",
        tiers_id=sample_tiers.id,
        date_facture=datetime(2026, 3, 15, tzinfo=timezone.utc),
        date_echeance=datetime(2026, 4, 15, tzinfo=timezone.utc),
        notes="Merci pour votre confiance.",
        total_ht=Decimal("1500.00"),
        total_tva=Decimal("200.00"),
        total_ttc=Decimal("1700.00"),
        user_id=admin_user.id,
    )
    db.add(facture)
    db.flush()

    db.add(LigneFacture(
        facture_id=facture.id,
        designation="Préstation été — 20 %",
        quantite=Decimal("10"),
        prix_unitaire_ht=Decimal("100"),
        montant_ht=Decimal("1000.00"),
        montant_tva=Decimal("200.00"),
        montant_ttc=Decimal("1200.00"),
        taux_tva_id=taux_tva_20.id,
    ))
    db.add(LigneFacture(
        facture_id=facture.id,
        designation="Frais de dossier",
        quantite=Decimal("1"),
        prix_unitaire_ht=Decimal("500"),
        montant_ht=Decimal("500.00"),
        montant_tva=Decimal("0.00"),
        montant_ttc=Decimal("500.00"),
        taux_tva_id=taux_tva_zero.id,
    ))
    db.commit()
    db.refresh(facture)
    return facture


@pytest.fixture()
def facture_brouillon(db, sample_tiers, taux_tva_zero, admin_user):
    from models import Facture, LigneFacture

    facture = Facture(
        numero="F-VTE-2026-0099",
        type="VENTE",
        statut="BROUILLON",
        tiers_id=sample_tiers.id,
        date_facture=datetime(2026, 1, 1, tzinfo=timezone.utc),
        total_ht=Decimal("100"),
        total_tva=Decimal("0"),
        total_ttc=Decimal("100"),
        user_id=admin_user.id,
    )
    db.add(facture)
    db.flush()
    db.add(LigneFacture(
        facture_id=facture.id,
        designation="Ligne test",
        quantite=Decimal("1"),
        prix_unitaire_ht=Decimal("100"),
        montant_ht=Decimal("100"),
        montant_tva=Decimal("0"),
        montant_ttc=Decimal("100"),
        taux_tva_id=taux_tva_zero.id,
    ))
    db.commit()
    db.refresh(facture)
    return facture


class TestFacturationPdf:
    def test_pdf_emise_ok(self, api_client, auth_headers, facture_emise_2_lignes):
        resp = api_client.get(
            f"/api/factures/{facture_emise_2_lignes.id}/pdf",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content[:4] == b"%PDF"
        assert len(resp.content) > 1024
        assert "attachment" in resp.headers.get("content-disposition", "")
        assert "F-VTE-2026-0001.pdf" in resp.headers.get("content-disposition", "")

    def test_pdf_facture_inexistante(self, api_client, auth_headers):
        resp = api_client.get("/api/factures/99999/pdf", headers=auth_headers)
        assert resp.status_code == 404

    def test_pdf_brouillon_autorise(self, api_client, auth_headers, facture_brouillon):
        resp = api_client.get(
            f"/api/factures/{facture_brouillon.id}/pdf",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.content.startswith(b"%PDF")

    def test_pdf_emise_creates_audit_log(self, api_client, auth_headers, facture_emise_2_lignes, db):
        from models import AuditLog

        resp = api_client.get(
            f"/api/factures/{facture_emise_2_lignes.id}/pdf",
            headers=auth_headers,
        )
        assert resp.status_code == 200

        audit = (
            db.query(AuditLog)
            .filter(
                AuditLog.resource_type == "Facture",
                AuditLog.resource_id == str(facture_emise_2_lignes.id),
            )
            .order_by(AuditLog.id.desc())
            .first()
        )
        assert audit is not None
        assert "Export PDF" in audit.details
        assert audit.action.value == "EXPORT"

    def test_pdf_reflects_db_parametres(self, api_client, auth_headers, facture_emise_2_lignes, db):
        from models import ParametresSociete
        from pdf_service import generate_facture_pdf, get_societe_config

        db.merge(ParametresSociete(
            id=1,
            nom="Société PDF Test SA",
            adresse="1 rue du Test\n75001 Paris",
            siret="11122233344455",
            tva_intracom="FR11122233344",
            logo_url=None,
        ))
        db.commit()

        societe = get_societe_config(db)
        assert societe["nom"] == "Société PDF Test SA"
        pdf_bytes = generate_facture_pdf(facture_emise_2_lignes, societe)
        assert pdf_bytes[:4] == b"%PDF"
        assert len(pdf_bytes) > 1024

    def test_pdf_annulee_refusee_sans_audit(self, api_client, auth_headers, facture_brouillon, db):
        from models import AuditLog

        facture_brouillon.statut = "ANNULEE"
        db.commit()
        count_before = db.query(AuditLog).count()
        resp = api_client.get(
            f"/api/factures/{facture_brouillon.id}/pdf",
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert db.query(AuditLog).count() == count_before

    def test_pdf_sans_permission(self, api_client, comptable_user, facture_emise_2_lignes, db):
        from models import UserPermission
        from permissions import Permission

        facture_id = facture_emise_2_lignes.id
        comptable_email = comptable_user.email
        comptable_user.is_email_verified = True
        db.add(UserPermission(
            user_id=comptable_user.id,
            permission=Permission.FACTURES_READ.value,
            granted=False,
        ))
        db.commit()

        login = api_client.post(
            "/api/auth/login",
            json={"email": comptable_email, "password": "Test@1234"},
        )
        token = login.cookies.get("access_token")
        headers = {"Authorization": f"Bearer {token}"}

        resp = api_client.get(
            f"/api/factures/{facture_id}/pdf",
            headers=headers,
        )
        assert resp.status_code == 403
