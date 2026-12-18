"""Tests unitaires — récurrence, relances, imports bancaires, rapprochement.

Scénarios couverts : 8 (trésorerie), 12 (récurrence et relances).
"""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import models
from import_bancaire.csv_parser import parse_csv
from import_bancaire.mt940_parser import parse_mt940
from import_bancaire.ofx_parser import parse_ofx
from import_bancaire.service import ImportParseError
from recurrence_service import emission_suivante, premiere_emission
from relance_service import NIVEAU_MAX, get_templates_relance
from services.matching_scoring import _libelle_similarity, montant_coherent, score_match

P = models.PeriodiciteRecurrence
FIX = Path(__file__).resolve().parent.parent / "fixtures"
UTC = timezone.utc


class TestRecurrence:
    def test_premiere_emission_meme_mois_si_jour_a_venir(self):
        assert premiere_emission(datetime(2026, 1, 5, tzinfo=UTC), 15, P.MENSUELLE) == datetime(2026, 1, 15, tzinfo=UTC)

    def test_premiere_emission_periode_suivante_si_jour_passe(self):
        assert premiere_emission(datetime(2026, 1, 20, tzinfo=UTC), 15, P.MENSUELLE) == datetime(2026, 2, 15, tzinfo=UTC)

    @pytest.mark.parametrize("periodicite,mois", [
        (P.MENSUELLE, 2), (P.TRIMESTRIELLE, 4), (P.SEMESTRIELLE, 7), (P.ANNUELLE, 1),
    ])
    def test_emission_suivante(self, periodicite, mois):
        suivante = emission_suivante(datetime(2026, 1, 15, tzinfo=UTC), 15, periodicite)
        assert suivante.month == mois and suivante.day == 15
        assert suivante.year == (2027 if periodicite == P.ANNUELLE else 2026)

    def test_jour_31_replie_sur_fin_de_mois(self):
        assert emission_suivante(datetime(2026, 1, 31, tzinfo=UTC), 31, P.MENSUELLE).day == 28
        assert emission_suivante(datetime(2028, 1, 31, tzinfo=UTC), 31, P.MENSUELLE).day == 29  # bissextile

    def test_passage_d_annee(self):
        assert emission_suivante(datetime(2026, 12, 10, tzinfo=UTC), 10, P.MENSUELLE) == datetime(2027, 1, 10, tzinfo=UTC)


class TestRelances:
    @pytest.mark.parametrize("niveau", range(1, NIVEAU_MAX + 1))
    def test_templates_par_niveau(self, niveau):
        t = get_templates_relance(niveau)
        assert t["objet"] and t["corps"]

    @pytest.mark.parametrize("niveau", [0, NIVEAU_MAX + 1, -1])
    def test_niveau_invalide(self, niveau):
        with pytest.raises(HTTPException) as e:
            get_templates_relance(niveau)
        assert e.value.status_code == 422

    def test_le_ton_monte_avec_le_niveau(self):
        assert get_templates_relance(1)["objet"] != get_templates_relance(NIVEAU_MAX)["objet"]


class TestParsersBancaires:
    def test_csv_point_virgule_et_sens_deduit_du_signe(self):
        rows = parse_csv("date_operation;libelle;montant\n2026-01-10;Virement;-1 500,50\n2026-01-11;Encaissement;200,00\n", 7)
        assert [(r.sens, r.montant) for r in rows] == [("DEBIT", Decimal("1500.50")), ("CREDIT", Decimal("200.00"))]
        assert rows[0].reference_banque == "IMP-7-2"

    def test_csv_vide(self):
        with pytest.raises(ImportParseError):
            parse_csv("   ", 1)

    def test_csv_utf8_bom(self):
        rows = parse_csv("\ufeffdate_operation,libelle,montant,sens\n2026-01-10,Café,10,CREDIT\n".encode("utf-8"), 1)
        assert rows[0].libelle == "Café"

    def test_mt940(self):
        rows = parse_mt940((FIX / "sample.mt940").read_bytes())
        assert [(r.sens, r.montant) for r in rows] == [("DEBIT", Decimal("150.00")), ("CREDIT", Decimal("500.00"))]
        assert rows[0].reference_banque

    def test_ofx(self):
        rows = parse_ofx((FIX / "sample.ofx").read_bytes())
        assert rows and all(r.montant > 0 and r.sens in ("DEBIT", "CREDIT") for r in rows)


def _tx(montant, sens, jour, libelle):
    return SimpleNamespace(montant=Decimal(str(montant)), sens=sens, date_operation=jour, libelle=libelle)


def _ligne(debit=0, credit=0, libelle="Facture F-2026-001"):
    return SimpleNamespace(debit=Decimal(str(debit)), credit=Decimal(str(credit)), libelle=libelle)


def _ecr(jour):
    return SimpleNamespace(date_ecriture=jour, libelle="Facture F-2026-001")


class TestRapprochementScoring:
    def test_correspondance_parfaite(self):
        score, criteres = score_match(_tx(1000, "CREDIT", "2026-01-10", "Facture F-2026-001"), _ligne(debit=1000), _ecr("2026-01-10"))
        assert score == 100 and set(criteres) == {"montant", "sens", "date", "libelle"}

    def test_montant_different(self):
        score, criteres = score_match(_tx(900, "CREDIT", "2026-01-10", "Facture F-2026-001"), _ligne(debit=1000), _ecr("2026-01-10"))
        assert "montant" not in criteres and score == 60

    def test_tolerance_de_date(self):
        _, ok = score_match(_tx(1, "CREDIT", "2026-01-13", "x"), _ligne(debit=1), _ecr("2026-01-10"))
        _, ko = score_match(_tx(1, "CREDIT", "2026-01-14", "x"), _ligne(debit=1), _ecr("2026-01-10"))
        assert "date" in ok and "date" not in ko

    def test_tolerance_montant_un_centime(self):
        assert montant_coherent(_tx("100.01", "CREDIT", "2026-01-01", ""), _ligne(debit=100))
        assert not montant_coherent(_tx("100.02", "CREDIT", "2026-01-01", ""), _ligne(debit=100))

    def test_similarite_libelle(self):
        assert _libelle_similarity("", "abc") == 0.0
        assert _libelle_similarity("Facture F-1", "facture f-1") == 1.0
        assert _libelle_similarity("abc", "xyz") < 0.6
