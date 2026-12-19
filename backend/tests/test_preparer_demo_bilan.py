"""Script de préparation de la démo : renommage de marque et écriture d'ouverture (capital, immobilisations)."""
from decimal import Decimal

import pytest

import models
from models import CompteGeneral, TypeCompteGeneral
from scripts import preparer_demo_bilan as p


@pytest.fixture()
def plan(db, admin_user, sample_journal):
    classes = {}
    for n in (1, 2, 4, 5):
        c = models.ClasseComptable(numero=n, libelle=f"Classe {n}")
        db.add(c)
        db.flush()
        classes[n] = c
    spec = [("101", "Capital social", TypeCompteGeneral.PASSIF, 1), ("213", "Bâtiments", TypeCompteGeneral.ACTIF, 2),
            ("232", "Matériel de transport", TypeCompteGeneral.ACTIF, 2), ("234", "Mobilier", TypeCompteGeneral.ACTIF, 2),
            ("244", "Matériel informatique", TypeCompteGeneral.ACTIF, 2), ("521", "Banque", TypeCompteGeneral.ACTIF, 5),
            ("4110001", "Client Samsung", TypeCompteGeneral.ACTIF, 4)]
    for numero, libelle, typ, cl in spec:
        db.add(CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=classes[cl].id, chart_of_accounts="SYSCOHADA"))
    db.add(models.Tiers(code="CLI-1", raison_sociale="SAMSUNG Côte d'Ivoire", type="CLIENT"))
    db.commit()


def test_renomme_la_marque_sans_toucher_au_reste(db, plan):
    assert p.renommer_marque(db, "Samsung", "Alpha") == {"comptes": 1, "tiers": 1}
    assert db.query(CompteGeneral).filter_by(numero="4110001").one().libelle == "Client Alpha"
    assert db.query(models.Tiers).one().raison_sociale == "Alpha Côte d'Ivoire"
    assert db.query(CompteGeneral).filter_by(numero="521").one().libelle == "Banque"


def test_ouverture_equilibree_capital_et_immobilisations_une_seule_fois(db, plan):
    assert p.passer_ouverture(db, None) is True
    db.commit()
    assert p.passer_ouverture(db, None) is False
    e = db.query(models.EcritureGrandLivre).one()
    assert sum(l.debit for l in e.lignes) == sum(l.credit for l in e.lignes) == Decimal("305000000")
    credits = {l.compte.numero: l.credit for l in e.lignes if l.credit}
    assert credits == {"101": Decimal("305000000")}


def test_ouverture_refusee_dans_une_periode_cloturee(db, plan):
    db.add(models.PeriodeComptable(libelle="Jan", exercice=2026, mois_debut=1, mois_fin=1, is_closed=True))
    db.commit()
    from datetime import datetime, timezone
    with pytest.raises(SystemExit):
        p.passer_ouverture(db, datetime(2026, 1, 15, tzinfo=timezone.utc))
