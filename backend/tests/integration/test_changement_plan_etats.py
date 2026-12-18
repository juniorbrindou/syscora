"""Un changement de plan comptable ne doit faire disparaître aucune écriture des états."""
from datetime import datetime, timezone

import models
from tests.integration.conftest import ANNEE, D, ligne


def _ancien_plan_ecriture(db, admin_user, journal_id):
    """Écriture passée sur des comptes PCG alors que le plan actif est SYSCOHADA (cas réel de la bascule)."""
    classe4 = models.ClasseComptable(numero=4, libelle="Tiers (PCG)", chart_of_accounts="PCG")
    classe7 = models.ClasseComptable(numero=7, libelle="Produits (PCG)", chart_of_accounts="PCG")
    db.add_all([classe4, classe7])
    db.flush()
    client = models.CompteGeneral(numero="4110001", libelle="Clients (PCG)", type=models.TypeCompteGeneral.ACTIF,
                                  classe_id=classe4.id, chart_of_accounts="PCG")
    produit = models.CompteGeneral(numero="706000", libelle="Prestations (PCG)", type=models.TypeCompteGeneral.PRODUIT,
                                   classe_id=classe7.id, chart_of_accounts="PCG")
    db.add_all([client, produit])
    db.flush()
    ec = models.EcritureGrandLivre(
        reference="GL-VTE-F-VTE-2026-0001", date_ecriture=datetime(ANNEE, 6, 5, tzinfo=timezone.utc),
        libelle="Vente ancien plan", journal_id=journal_id, user_id=admin_user.id)
    ec.lignes = [models.LigneEcriture(compte_id=client.id, debit=202500, credit=0),
                 models.LigneEcriture(compte_id=produit.id, debit=0, credit=202500)]
    db.add(ec)
    db.commit()


def test_ecriture_ancien_plan_visible_dans_tous_les_etats(compta, admin_user):
    _ancien_plan_ecriture(compta.db, admin_user, compta.journal("OD"))

    data, par_compte = compta.balance()
    assert D(data["total_debit"]) == D(202500) and D(data["total_credit"]) == D(202500)
    assert D(par_compte["4110001"]["debit_total"]) == D(202500)
    assert D(par_compte["706000"]["credit_total"]) == D(202500)

    r = compta.c.get("/api/rapports/resultat", params={"exercice": ANNEE}, headers=compta.h).json()["data"]
    assert D(r["total_produits"]) == D(202500) and D(r["resultat_net"]) == D(202500)

    b = compta.c.get("/api/rapports/bilan", params={"exercice": ANNEE}, headers=compta.h).json()["data"]
    assert D(b["total_actif"]) == D(202500) and D(b["total_passif"]) == D(202500)

    k = compta.c.get("/api/dashboard/kpis", params={"annee": ANNEE}, headers=compta.h).json()["data"]
    assert k["total_produits"] == 202500 and k["resultat"] == 202500


def test_deux_plans_cohabitent_et_la_balance_reste_equilibree(compta, admin_user):
    _ancien_plan_ecriture(compta.db, admin_user, compta.journal("OD"))
    r = compta.ecriture([ligne(compta.compte("411"), debit=100000), ligne(compta.compte("701"), credit=100000)],
                        date="2026-07-01")
    assert r.status_code == 201, r.text

    data, par_compte = compta.balance()
    assert {"4110001", "706000", "411", "701"} <= set(par_compte)
    assert D(data["total_debit"]) == D(data["total_credit"]) == D(302500)
    k = compta.c.get("/api/dashboard/kpis", params={"annee": ANNEE}, headers=compta.h).json()["data"]
    assert k["total_produits"] == 302500
