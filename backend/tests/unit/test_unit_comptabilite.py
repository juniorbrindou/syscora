"""Tests unitaires — règles comptables pures (aucune base, aucun HTTP).

Scénarios couverts : 3 (intégrité), 4 (périodes), 6 (devises/plans).
"""
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import models
import schemas
from devise_service import decimales, symbole
from gl_validation import assert_ecriture_equilibree
from periode_service import date_in_periode, periode_bounds


def L(debit=0, credit=0):
    return SimpleNamespace(debit=Decimal(str(debit)), credit=Decimal(str(credit)))


class TestEquilibreEcriture:
    def test_equilibree(self):
        assert_ecriture_equilibree([L(100), L(0, 100)])

    def test_plusieurs_lignes(self):
        assert_ecriture_equilibree([L(118000), L(0, 100000), L(0, 18000)])

    def test_tolerance_un_centime(self):
        assert_ecriture_equilibree([L("100.00"), L(0, "99.99")])

    def test_au_dela_de_la_tolerance(self):
        with pytest.raises(ValueError, match="déséquilibrée"):
            assert_ecriture_equilibree([L(100), L(0, "99.98")])

    @pytest.mark.parametrize("lignes", [[L(100)], []])
    def test_moins_de_deux_lignes(self, lignes):
        with pytest.raises(ValueError, match="au moins 2"):
            assert_ecriture_equilibree(lignes)

    def test_montant_negatif(self):
        with pytest.raises(ValueError, match="négatif"):
            assert_ecriture_equilibree([L(-5), L(0, -5)])

    def test_debit_et_credit_simultanes(self):
        with pytest.raises(ValueError, match="simultanés"):
            assert_ecriture_equilibree([L(100, 100), L(0, 0)])

    def test_total_nul(self):
        with pytest.raises(ValueError, match="nul"):
            assert_ecriture_equilibree([L(0, 0), L(0, 0)])


class TestSchemaLigneEcriture:
    def test_arrondi_deux_decimales(self):
        lg = schemas.LigneEcritureCreate(compte_id=1, debit="10.456")
        assert lg.debit == Decimal("10.46")

    @pytest.mark.parametrize("kw", [{"debit": -1}, {"credit": -0.01}])
    def test_negatif_refuse(self, kw):
        with pytest.raises(ValidationError):
            schemas.LigneEcritureCreate(compte_id=1, **kw)

    def test_les_deux_cotes_refuses(self):
        with pytest.raises(ValidationError):
            schemas.LigneEcritureCreate(compte_id=1, debit=1, credit=1)

    def test_ligne_a_zero_acceptee(self):
        assert schemas.LigneEcritureCreate(compte_id=1).debit == 0


def periode(exercice, debut, fin):
    return SimpleNamespace(exercice=exercice, mois_debut=debut, mois_fin=fin)


class TestPeriodes:
    def test_bornes_trimestre(self):
        d, f = periode_bounds(periode(2026, 1, 3))
        assert d == datetime(2026, 1, 1, tzinfo=timezone.utc)
        assert f == datetime(2026, 4, 1, tzinfo=timezone.utc)

    def test_bornes_decembre_fin_d_annee(self):
        _, f = periode_bounds(periode(2026, 12, 12))
        assert f == datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    @pytest.mark.parametrize("jour,attendu", [
        (datetime(2026, 1, 1), True),
        (datetime(2026, 3, 31, 23, 59), True),
        (datetime(2026, 4, 1), False),
        (datetime(2025, 12, 31), False),
    ])
    def test_date_dans_periode(self, jour, attendu):
        assert date_in_periode(jour, periode(2026, 1, 3)) is attendu

    def test_date_naive_traitee_comme_utc(self):
        assert date_in_periode(datetime(2026, 2, 10), periode(2026, 2, 2))


class TestDevise:
    @pytest.mark.parametrize("code,sym,dec", [
        ("XOF", "F CFA", 0), ("XAF", "F CFA", 0), ("EUR", "€", 2), ("USD", "$", 2),
    ])
    def test_devises_connues(self, code, sym, dec):
        assert symbole(code) == sym and decimales(code) == dec

    def test_devise_inconnue_repli(self):
        assert symbole("CHF") == "CHF" and decimales("CHF") == 2


class TestPermissionsParRole:
    from permissions import ROLE_PERMISSIONS, Permission

    def test_admin_a_toutes_les_permissions(self):
        assert self.ROLE_PERMISSIONS[models.RoleEnum.ADMIN] == set(self.Permission)

    def test_comptable_ne_supprime_pas_les_factures(self):
        p = self.ROLE_PERMISSIONS[models.RoleEnum.COMPTABLE]
        assert self.Permission.FACTURES_DELETE not in p
        assert self.Permission.FACTURES_WRITE in p

    def test_manager_est_en_lecture_sur_les_ecritures(self):
        p = self.ROLE_PERMISSIONS[models.RoleEnum.MANAGER]
        assert self.Permission.ECRITURES_READ in p
        assert self.Permission.ECRITURES_WRITE not in p
        assert self.Permission.EXERCICE_CLOTURE not in p
