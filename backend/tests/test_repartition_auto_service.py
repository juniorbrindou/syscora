"""Tests moteur répartition automatique (TICKET-106 / 113)."""
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException

import models
import repartition_auto_service as ras


@pytest.fixture()
def axes(db):
    axe_a = models.AxeAnalytique(code="CC-A", libelle="Centre A", type=models.TypeAxe.CENTRE_COUT)
    axe_b = models.AxeAnalytique(code="CC-B", libelle="Centre B", type=models.TypeAxe.CENTRE_COUT)
    db.add_all([axe_a, axe_b])
    db.commit()
    db.refresh(axe_a)
    db.refresh(axe_b)
    return axe_a, axe_b


@pytest.fixture()
def regle_fixe(db, axes, admin_user):
    axe_a, axe_b = axes
    regle = models.RegleRepartition(
        libelle="Test 70-30",
        type_cle=models.TypeCleRepartition.FIXE,
        compte_prefix="6",
        is_active=True,
    )
    db.add(regle)
    db.flush()
    db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_a.id, pourcentage=70))
    db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_b.id, pourcentage=30))
    db.commit()
    regle = (
        db.query(models.RegleRepartition)
        .filter(models.RegleRepartition.id == regle.id)
        .first()
    )
    return regle


@pytest.fixture()
def ecriture_charge(db, axes, admin_user):
    compte = models.CompteAnalytique(code="626000", libelle="Frais telecom", type=models.TypeCompte.CHARGE)
    db.add(compte)
    db.flush()
    ecriture = models.EcritureAnalytique(
        reference="ECR-TEST-00001",
        date_ecriture=datetime(2026, 3, 1, tzinfo=timezone.utc),
        libelle="Frais test",
        montant=1000.00,
        sens=models.SensEcriture.DEBIT,
        devise="EUR",
        compte_id=compte.id,
        axe_id=axes[0].id,
        user_id=admin_user.id,
    )
    db.add(ecriture)
    db.commit()
    db.refresh(ecriture)
    return ecriture


def test_compute_lignes_fixe_somme_100(db, regle_fixe):
    regle = ras.load_regle(db, regle_fixe.id)
    lignes = ras.compute_lignes(regle, Decimal("1000"))
    assert len(lignes) == 2
    assert sum(l.montant_reparti for l in lignes) == Decimal("1000.00")
    assert lignes[0].montant_reparti == Decimal("700.00")
    assert lignes[1].montant_reparti == Decimal("300.00")


def test_arrondi_trois_lignes(db, axes):
    axe_a, axe_b = axes
    axe_c = models.AxeAnalytique(code="CC-C", libelle="C", type=models.TypeAxe.CENTRE_COUT)
    db.add(axe_c)
    db.commit()
    regle = models.RegleRepartition(
        libelle="33-33-34",
        type_cle=models.TypeCleRepartition.FIXE,
        is_active=True,
    )
    db.add(regle)
    db.flush()
    for axe, pct in [(axe_a, 33.33), (axe_b, 33.33), (axe_c, 33.34)]:
        db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe.id, pourcentage=pct))
    db.commit()
    regle = ras.load_regle(db, regle.id)
    lignes = ras.compute_lignes(regle, Decimal("10.00"))
    assert sum(l.montant_reparti for l in lignes) == Decimal("10.00")


def test_simulate_sans_persist_repartition(db, regle_fixe, ecriture_charge):
    batch = ras.simulate(db, regle_fixe.id)
    assert batch.nb_traitees == 1
    assert batch.previews[0].montant == Decimal("1000.00")
    assert db.query(models.RepartitionAnalytique).count() == 0


def test_execute_cree_repartition(db, regle_fixe, ecriture_charge, admin_user):
    execution, batch = ras.execute(db, regle_fixe.id, admin_user.id)
    db.commit()
    assert batch.nb_traitees == 1
    assert db.query(models.RepartitionAnalytique).count() == 1
    repartition = db.query(models.RepartitionAnalytique).first()
    assert repartition.lignes[0].montant_reparti + repartition.lignes[1].montant_reparti == Decimal("1000.00")
    assert execution.id is not None


def test_execute_idempotent_skip(db, regle_fixe, ecriture_charge, admin_user):
    ras.execute(db, regle_fixe.id, admin_user.id)
    db.commit()
    batch = ras.simulate(db, regle_fixe.id)
    assert batch.nb_traitees == 0


def test_regle_pourcentage_invalide(db, axes):
    regle = models.RegleRepartition(
        libelle="Bad",
        type_cle=models.TypeCleRepartition.FIXE,
        is_active=True,
    )
    db.add(regle)
    db.flush()
    db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axes[0].id, pourcentage=50))
    db.commit()
    regle = ras.load_regle(db, regle.id)
    with pytest.raises(HTTPException) as exc:
        ras.validate_regle_lignes(regle)
    assert exc.value.status_code == 400
