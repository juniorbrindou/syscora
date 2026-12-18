"""Tests validation équilibre débit/crédit — TICKET-009."""
import pytest
from decimal import Decimal

from gl_validation import assert_ecriture_equilibree, TOLERANCE_EQUILIBRE


class LigneStub:
    def __init__(self, debit, credit):
        self.debit = Decimal(str(debit))
        self.credit = Decimal(str(credit))


class TestGlValidationUnit:
    def test_equilibre_exact(self):
        assert_ecriture_equilibree([
            LigneStub(100, 0),
            LigneStub(0, 100),
        ])

    def test_tolerance_arrondi(self):
        assert_ecriture_equilibree([
            LigneStub("100.00", 0),
            LigneStub(0, "99.99"),
        ])

    def test_desequilibre_au_dela_tolerance(self):
        with pytest.raises(ValueError, match="déséquilibrée"):
            assert_ecriture_equilibree([
                LigneStub(100, 0),
                LigneStub(0, 90),
            ])

    def test_une_seule_ligne(self):
        with pytest.raises(ValueError, match="au moins 2 lignes"):
            assert_ecriture_equilibree([LigneStub(100, 0)])

    def test_debit_credit_simultanes(self):
        with pytest.raises(ValueError, match="simultanés"):
            assert_ecriture_equilibree([
                LigneStub(50, 50),
                LigneStub(0, 100),
            ])

    def test_montant_negatif(self):
        with pytest.raises(ValueError, match="négatif"):
            assert_ecriture_equilibree([
                LigneStub(-5, 0),
                LigneStub(0, -5),
            ])

    def test_montant_nul(self):
        with pytest.raises(ValueError, match="nul"):
            assert_ecriture_equilibree([
                LigneStub(0, 0),
                LigneStub(0, 0),
            ])


class TestGlValidationApi:
    def test_ligne_debit_credit_simultanes_api(self, client, auth_headers, sample_journal, sample_compte_general, sample_classe, db):
        from models import CompteGeneral, TypeCompteGeneral

        compte2 = CompteGeneral(
            numero="512010",
            libelle="Banque test",
            type=TypeCompteGeneral.ACTIF,
            classe_id=sample_classe.id,
        )
        db.add(compte2)
        db.commit()

        resp = client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Ligne invalide",
            "journal_id": sample_journal.id,
            "lignes": [
                {"compte_id": sample_compte_general.id, "debit": 50, "credit": 50},
                {"compte_id": compte2.id, "debit": 0, "credit": 50},
            ],
        })
        assert resp.status_code == 422

    def test_tolerance_api(self, client, auth_headers, sample_journal, sample_compte_general, sample_classe, db):
        from models import CompteGeneral, TypeCompteGeneral

        comptes = []
        for num, lib in [("601001", "Charge A"), ("601002", "Charge B"), ("512011", "Banque")]:
            c = CompteGeneral(
                numero=num,
                libelle=lib,
                type=TypeCompteGeneral.CHARGE if num.startswith("601") else TypeCompteGeneral.ACTIF,
                classe_id=sample_classe.id,
            )
            db.add(c)
            comptes.append(c)
        db.commit()
        for c in comptes:
            db.refresh(c)

        resp = client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Arrondi toléré",
            "journal_id": sample_journal.id,
            "lignes": [
                {"compte_id": comptes[0].id, "debit": 100.00, "credit": 0},
                {"compte_id": comptes[2].id, "debit": 0, "credit": 99.99},
            ],
        })
        assert resp.status_code == 201
