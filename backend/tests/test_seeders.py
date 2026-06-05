"""Tests seeders plans comptables."""

import models
from seeders.orchestrator import seed_all


def test_seed_all_idempotent(db):
    first = seed_all(db)
    assert any(r.get("plan") == "PCG" for r in first)
    assert any(r.get("plan") == "SYSCOHADA" for r in first)

    nb_registry_1 = db.query(models.ChartRegistry).count()
    nb_comptes_1 = db.query(models.CompteGeneral).count()
    nb_config_1 = db.query(models.PlanCompteConfig).count()

    second = seed_all(db)
    assert all(r.get("skipped", False) for r in second if "skipped" in r)

    nb_registry_2 = db.query(models.ChartRegistry).count()
    nb_comptes_2 = db.query(models.CompteGeneral).count()
    nb_config_2 = db.query(models.PlanCompteConfig).count()
    assert nb_registry_2 == nb_registry_1
    assert nb_comptes_2 == nb_comptes_1
    assert nb_config_2 == nb_config_1


def test_seed_all_dry_run(db):
    seed_all(db, dry_run=True, force=True)
    assert db.query(models.ChartRegistry).count() == 0
    assert db.query(models.CompteGeneral).count() == 0

