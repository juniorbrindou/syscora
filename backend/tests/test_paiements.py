"""Tests du suivi des paiements."""
import pytest
from decimal import Decimal
from datetime import datetime, timezone


@pytest.fixture()
def taux_tva_zero(db):
    from models import TauxTVA
    tva = TauxTVA(taux=0.0, libelle="Hors TVA")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def compte_411(db, sample_classe):
    from models import CompteGeneral, TypeCompteGeneral
    c = CompteGeneral(numero="411000", libelle="Clients", type=TypeCompteGeneral.ACTIF, classe_id=sample_classe.id)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture()
def journal_bnq(db):
    from models import Journal, TypeJournal
    j = Journal(code="BNQ", libelle="Banque", type=TypeJournal.BANQUE)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@pytest.fixture()
def journal_vte(db):
    from models import Journal, TypeJournal
    j = Journal(code="VTE", libelle="Ventes", type=TypeJournal.VENTES)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@pytest.fixture()
def compte_banque(db, sample_classe, journal_bnq):
    from models import CompteGeneral, TypeCompteGeneral, CompteBancaire
    cg = CompteGeneral(numero="512000", libelle="Banque principale", type=TypeCompteGeneral.ACTIF, classe_id=sample_classe.id)
    db.add(cg)
    db.commit()
    db.refresh(cg)
    cb = CompteBancaire(code="BNQ-MAIN", libelle="Banque principale", compte_gl_id=cg.id)
    db.add(cb)
    db.commit()
    db.refresh(cb)
    return cb


@pytest.fixture()
def facture_emise(db, sample_tiers, taux_tva_zero, admin_user, journal_vte):
    """Crée une facture VENTE déjà émise (statut EMISE)."""
    from models import Facture, LigneFacture
    facture = Facture(
        numero="F-VTE-2026-0001",
        type="VENTE",
        statut="EMISE",
        tiers_id=sample_tiers.id,
        date_facture=datetime(2026, 1, 15, tzinfo=timezone.utc),
        total_ht=Decimal("1000"),
        total_tva=Decimal("0"),
        total_ttc=Decimal("1000"),
        user_id=admin_user.id,
    )
    db.add(facture)
    db.flush()
    ligne = LigneFacture(
        facture_id=facture.id,
        designation="Prestation de services",
        quantite=Decimal("1"),
        prix_unitaire_ht=Decimal("1000"),
        montant_ht=Decimal("1000"),
        montant_tva=Decimal("0"),
        montant_ttc=Decimal("1000"),
        taux_tva_id=taux_tva_zero.id,
    )
    db.add(ligne)
    db.commit()
    db.refresh(facture)
    return facture


class TestPaiements:
    def test_paiement_total(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq, db):
        resp = client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={
                "montant": "1000.00",
                "date_paiement": "2026-01-20T00:00:00Z",
                "mode": "VIREMENT",
                "compte_bancaire_id": compte_banque.id,
            },
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert Decimal(str(data["montant"])) == Decimal("1000")
        assert data["mode"] == "VIREMENT"
        assert data["ecriture_gl_id"] is not None

        # Vérifier que la facture est PAYEE
        from models import Facture
        db.expire_all()
        facture = db.query(Facture).filter(Facture.id == facture_emise.id).first()
        assert facture.statut == "PAYEE"

    def test_paiement_partiel(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq, db):
        resp = client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={
                "montant": "400.00",
                "date_paiement": "2026-01-20T00:00:00Z",
                "mode": "CHEQUE",
                "compte_bancaire_id": compte_banque.id,
            },
        )
        assert resp.status_code == 201

        # La facture ne doit PAS être PAYEE (400 < 1000)
        from models import Facture
        db.expire_all()
        facture = db.query(Facture).filter(Facture.id == facture_emise.id).first()
        assert facture.statut == "EMISE"

    def test_paiement_depasse_montant(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq):
        resp = client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={
                "montant": "1500.00",
                "date_paiement": "2026-01-20T00:00:00Z",
                "mode": "VIREMENT",
                "compte_bancaire_id": compte_banque.id,
            },
        )
        assert resp.status_code == 400
        assert "restant" in resp.json()["message"].lower()

    def test_paiement_facture_brouillon(self, client, auth_headers, sample_tiers, taux_tva_zero, admin_user, compte_banque, db):
        from models import Facture
        f = Facture(
            numero="F-VTE-2026-BROUILLON",
            type="VENTE",
            statut="BROUILLON",
            tiers_id=sample_tiers.id,
            date_facture=datetime(2026, 1, 1, tzinfo=timezone.utc),
            total_ht=Decimal("500"),
            total_tva=Decimal("0"),
            total_ttc=Decimal("500"),
            user_id=admin_user.id,
        )
        db.add(f)
        db.commit()

        resp = client.post(
            f"/api/factures/{f.id}/paiements",
            headers=auth_headers,
            json={"montant": "500.00", "date_paiement": "2026-01-10T00:00:00Z", "mode": "VIREMENT", "compte_bancaire_id": compte_banque.id},
        )
        assert resp.status_code == 400

    def test_list_paiements(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq):
        client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={"montant": "300.00", "date_paiement": "2026-01-20T00:00:00Z", "mode": "VIREMENT", "compte_bancaire_id": compte_banque.id},
        )
        resp = client.get(f"/api/factures/{facture_emise.id}/paiements", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_supprimer_paiement_remet_emise(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq, db):
        paiement = client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={"montant": "1000.00", "date_paiement": "2026-01-20T00:00:00Z", "mode": "VIREMENT", "compte_bancaire_id": compte_banque.id},
        )
        paiement_id = paiement.json()["data"]["id"]

        resp = client.delete(f"/api/paiements/{paiement_id}", headers=auth_headers)
        assert resp.status_code == 200

        from models import Facture
        db.expire_all()
        facture = db.query(Facture).filter(Facture.id == facture_emise.id).first()
        assert facture.statut == "EMISE"

    def test_paiement_cree_ecriture_gl(self, client, auth_headers, facture_emise, compte_banque, compte_411, journal_bnq, db):
        resp = client.post(
            f"/api/factures/{facture_emise.id}/paiements",
            headers=auth_headers,
            json={"montant": "1000.00", "date_paiement": "2026-01-20T00:00:00Z", "mode": "VIREMENT", "compte_bancaire_id": compte_banque.id},
        )
        ecriture_gl_id = resp.json()["data"]["ecriture_gl_id"]

        from models import EcritureGrandLivre, LigneEcriture
        ecriture = db.query(EcritureGrandLivre).filter(EcritureGrandLivre.id == ecriture_gl_id).first()
        assert ecriture is not None
        assert len(ecriture.lignes) == 2

        total_d = sum(Decimal(str(lg.debit)) for lg in ecriture.lignes)
        total_c = sum(Decimal(str(lg.credit)) for lg in ecriture.lignes)
        assert total_d == total_c == Decimal("1000")
