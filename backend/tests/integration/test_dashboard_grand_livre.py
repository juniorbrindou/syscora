"""Tout le tableau de bord part du grand livre : les écritures analytiques de démo n'y figurent pas."""
from datetime import datetime, timezone

import models
from tests.integration.conftest import ANNEE, ligne


def _get(compta, chemin, **params):
    r = compta.c.get(f"/api/dashboard/{chemin}", params=params, headers=compta.h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def test_bas_du_dashboard_coherent_avec_les_totaux(compta):
    compta.ecriture([ligne(compta.compte("601"), debit=300000), ligne(compta.compte("521"), credit=300000)],
                    date="2026-04-02", libelle="Achat marchandises")
    compta.ecriture([ligne(compta.compte("601"), debit=50000),
                     ligne(compta.compte("521"), credit=50000)], date="2026-05-02", libelle="Achat 2")
    compta.ecriture([ligne(compta.compte("521"), debit=900000), ligne(compta.compte("701"), credit=900000)],
                    date="2026-06-02", libelle="Vente")

    kpis = _get(compta, "kpis", annee=ANNEE)
    charges = _get(compta, "repartition-charges", annee=ANNEE)
    assert round(sum(c["montant"] for c in charges), 2) == kpis["total_charges"] == 350000
    assert charges[0]["compte"] == "601" and charges[0]["montant"] == 350000

    derniere = _get(compta, "dernieres-ecritures", limit=8)
    assert [e["libelle"] for e in derniere] == ["Vente", "Achat 2", "Achat marchandises"]
    assert derniere[0]["journal"] == "OD" and derniere[0]["montant"] == 900000
    assert len(derniere) == kpis["nb_ecritures"]
    assert kpis["nb_comptes_mouvementes"] == 3  # 601, 521, 701
    assert "nb_axes_actifs" not in kpis


def test_ecritures_analytiques_hors_grand_livre_absentes_du_dashboard(compta, admin_user):
    db = compta.db
    compte = models.CompteAnalytique(code="A601", libelle="Achats", type=models.TypeCompte.CHARGE)
    axe = models.AxeAnalytique(code="PRJ-ALPHA", libelle="Projet Alpha", type=models.TypeAxe.PROJET)
    db.add_all([compte, axe])
    db.flush()
    db.add(models.EcritureAnalytique(
        reference="ECR-20260630-00001", date_ecriture=datetime(2026, 6, 30, tzinfo=timezone.utc),
        libelle="Achat de marchandises", montant=545000, sens=models.SensEcriture.DEBIT,
        compte_id=compte.id, axe_id=axe.id, user_id=admin_user.id))
    db.commit()

    assert _get(compta, "dernieres-ecritures") == []
    assert _get(compta, "repartition-charges", annee=ANNEE) == []
    assert _get(compta, "kpis", annee=ANNEE)["total_charges"] == 0


def test_regroupement_autres_et_annee(compta):
    for i, num in enumerate(["601", "602", "603", "604", "605", "606", "607"]):
        try:
            cg = compta.compte(num)
        except AssertionError:
            continue
        compta.ecriture([ligne(cg, debit=1000 * (i + 1)), ligne(compta.compte("521"), credit=1000 * (i + 1))],
                        date="2026-03-03")
    compta.ecriture([ligne(compta.compte("601"), debit=777), ligne(compta.compte("521"), credit=777)],
                    date="2025-03-03")
    items = _get(compta, "repartition-charges", annee=ANNEE, top=2)
    total = sum(i["montant"] for i in items)
    assert total == _get(compta, "kpis", annee=ANNEE)["total_charges"]
    assert len(items) <= 3 and (len(items) < 3 or items[-1]["libelle"] == "Autres")
