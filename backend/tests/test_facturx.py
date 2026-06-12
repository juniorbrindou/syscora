"""Tests Epic 7 — Factur-X : XML EN 16931, round-trip, pré-contrôle (TICKET-164)."""
from datetime import datetime
from decimal import Decimal

import pytest

import facturx_service
import models


@pytest.fixture()
def sample_tva(db):
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20%")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def tva_10(db):
    tva = models.TauxTVA(taux=10.0, libelle="TVA 10%")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def tiers_conforme(db):
    tiers = models.Tiers(
        code="CLI-FX",
        raison_sociale="Client Factur-X SARL",
        type=models.TypeTiers.CLIENT,
        adresse="1 rue de la Paix\n75002 Paris",
        siret="12345678901234",
        tva_intracom="FR32123456789",
        code_pays="FR",
    )
    db.add(tiers)
    db.commit()
    db.refresh(tiers)
    return tiers


def _facture(db, tiers, statut, type_, lignes_spec, admin_id):
    total_ht = sum(Decimal(str(l[1])) * Decimal(str(l[2])) for l in lignes_spec)
    total_tva = sum(
        (Decimal(str(l[1])) * Decimal(str(l[2])) * Decimal(str(l[3].taux)) / 100).quantize(Decimal("0.01"))
        for l in lignes_spec
    )
    facture = models.Facture(
        numero=f"F-VTE-2026-{statut[:4]}{tiers.id:03d}",
        type=type_,
        statut=statut,
        tiers_id=tiers.id,
        date_facture=datetime(2026, 6, 12),
        date_echeance=datetime(2026, 7, 12),
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ht + total_tva,
        user_id=admin_id,
    )
    db.add(facture)
    db.flush()
    for designation, qte, pu, tva in lignes_spec:
        ht = (Decimal(str(qte)) * Decimal(str(pu))).quantize(Decimal("0.01"))
        tva_montant = (ht * Decimal(str(tva.taux)) / 100).quantize(Decimal("0.01"))
        db.add(models.LigneFacture(
            facture_id=facture.id,
            designation=designation,
            quantite=qte,
            prix_unitaire_ht=pu,
            montant_ht=ht,
            montant_tva=tva_montant,
            montant_ttc=ht + tva_montant,
            taux_tva_id=tva.id,
        ))
    db.commit()
    db.refresh(facture)
    return facture


@pytest.fixture()
def facture_emise(db, tiers_conforme, sample_tva, admin_user):
    return _facture(db, tiers_conforme, "EMISE", "VENTE",
                    [("Conseil", 2, 650, sample_tva)], admin_user.id)


class TestVerification:
    def test_facture_conforme(self, client, auth_headers, facture_emise):
        resp = client.get(f"/api/factures/{facture_emise.id}/facturx/verifier", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["conforme"] is True
        assert data["champs_manquants"] == []

    def test_tiers_sans_siret(self, client, auth_headers, db, sample_tva, admin_user):
        tiers = models.Tiers(code="CLI-NOSIRET", raison_sociale="Sans Siret",
                             type=models.TypeTiers.CLIENT, adresse="2 rue X\n75001 Paris")
        db.add(tiers)
        db.commit()
        facture = _facture(db, tiers, "EMISE", "VENTE", [("X", 1, 100, sample_tva)], admin_user.id)

        resp = client.get(f"/api/factures/{facture.id}/facturx/verifier", headers=auth_headers)
        data = resp.json()["data"]
        assert data["conforme"] is False
        assert any("SIRET du client" in c for c in data["champs_manquants"])

    def test_facture_brouillon_422(self, client, auth_headers, db, tiers_conforme, sample_tva, admin_user):
        facture = _facture(db, tiers_conforme, "BROUILLON", "VENTE", [("X", 1, 100, sample_tva)], admin_user.id)
        resp = client.get(f"/api/factures/{facture.id}/facturx/verifier", headers=auth_headers)
        assert resp.status_code == 422

    def test_facture_achat_422(self, client, auth_headers, db, tiers_conforme, sample_tva, admin_user):
        facture = _facture(db, tiers_conforme, "EMISE", "ACHAT", [("X", 1, 100, sample_tva)], admin_user.id)
        resp = client.get(f"/api/factures/{facture.id}/facturx/verifier", headers=auth_headers)
        assert resp.status_code == 422


class TestGeneration:
    def test_export_facturx_pdf(self, client, auth_headers, facture_emise):
        resp = client.get(f"/api/factures/{facture_emise.id}/facturx", headers=auth_headers)
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content.startswith(b"%PDF")
        assert "facturx-" in resp.headers["content-disposition"]

    def test_round_trip_xml(self, db, facture_emise):
        from facturx import get_facturx_xml_from_pdf

        pdf = facturx_service.generate_facturx_pdf(facture_emise, db)
        filename, xml = get_facturx_xml_from_pdf(pdf, check_xsd=True, check_schematron=False)
        assert filename == "factur-x.xml"
        assert b"F-VTE-2026" in xml
        assert b"1300.00" in xml  # total HT
        assert b"1560.00" in xml  # total TTC

    def test_ventilation_multi_taux(self, db, tiers_conforme, sample_tva, tva_10, admin_user):
        facture = _facture(db, tiers_conforme, "EMISE", "VENTE",
                           [("Conseil", 1, 1000, sample_tva), ("Formation", 1, 200, tva_10)],
                           admin_user.id)
        xml = facturx_service.build_cii_xml(facture, {
            "nom": "Vendeur SAS", "adresse": "1 rue Y\n75001 Paris",
            "siret": "98765432109876", "tva": "FR12987654321",
        })
        # deux blocs de ventilation TVA (10% et 20%)
        assert xml.count(b"<ram:ApplicableTradeTax><ram:CalculatedAmount>") == 2
        assert b"<ram:CalculatedAmount>200.00</ram:CalculatedAmount>" in xml  # 20% de 1000
        assert b"<ram:CalculatedAmount>20.00</ram:CalculatedAmount>" in xml   # 10% de 200

    def test_xml_valide_xsd(self, db, facture_emise):
        from facturx import xml_check_xsd

        xml = facturx_service.build_cii_xml(facture_emise, {
            "nom": "Vendeur SAS", "adresse": "1 rue Y\n75001 Paris",
            "siret": "98765432109876", "tva": "FR12987654321",
        })
        xml_check_xsd(xml, flavor="factur-x", level="en16931")  # lève si invalide
