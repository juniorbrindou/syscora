"""Intégration — scénarios 2 (cycle d'achat) et 5 (TVA)."""
from tests.integration.conftest import D, ligne


class TestCycleAchat:
    def test_facture_fournisseur_puis_decaissement_et_lettrage(self, compta):
        compta.exercice()
        four = compta.tiers("FOU001", "FOURNISSEUR")
        banque = compta.banque()

        f = compta.facture(four, type="ACHAT", date="2026-02-10",
                           lignes=[{"designation": "Fournitures", "quantite": 1, "prix_unitaire_ht": 100000}])
        assert (D(f["total_ht"]), D(f["total_tva"]), D(f["total_ttc"])) == (D(100000), D(18000), D(118000))
        assert f["statut"] == "EMISE"

        # Débit charge + TVA déductible / Crédit fournisseur
        assert compta.solde("401") == D(-118000)
        _, lignes = compta.balance()
        charges = sum(D(l["debit_total"]) - D(l["credit_total"]) for n, l in lignes.items() if n.startswith("6"))
        assert charges == D(100000)
        assert compta.solde("4451") == D(18000)   # TVA récupérable sur achats
        compta.assert_balance_equilibree()

        # décaissement en deux fois : 18 000 puis 100 000
        assert compta.payer(f["id"], banque, 18000, date="2026-02-20").status_code == 201
        assert compta.statut(f["id"]) == "EMISE"
        assert not any(compta.lettres("401"))
        assert compta.payer(f["id"], banque, 100000, date="2026-03-05").status_code == 201
        assert compta.statut(f["id"]) == "PAYEE"

        assert compta.solde("401") == D(0)
        assert compta.solde("521") == D(-118000)
        lettres = compta.lettres("401")
        assert len(lettres) == 3 and all(lettres) and len(set(lettres)) == 1
        compta.assert_balance_equilibree()

    def test_paiement_fournisseur_sur_facture_annulee_refuse(self, compta):
        compta.exercice()
        four = compta.tiers("FOU001", "FOURNISSEUR")
        banque = compta.banque()
        f = compta.facture(four, type="ACHAT")
        r = compta.c.patch(f"/api/factures/{f['id']}/annuler", headers=compta.h)
        assert r.status_code == 200
        assert compta.payer(f["id"], banque, 1000).status_code == 400


class TestTVA:
    def test_tva_collectee_par_taux(self, compta):
        compta.exercice()
        cli = compta.tiers()
        compta.facture(cli, lignes=[
            {"designation": "Taux normal", "quantite": 1, "prix_unitaire_ht": 100000, "taux_tva_id": compta.tva(18.0)},
            {"designation": "Taux réduit", "quantite": 1, "prix_unitaire_ht": 100000, "taux_tva_id": compta.tva(9.0)},
            {"designation": "Exonéré", "quantite": 1, "prix_unitaire_ht": 50000, "taux_tva_id": compta.tva(0.0)},
        ])
        assert compta.solde("4431") == D(-(18000 + 9000))
        assert compta.solde("411") == D(250000 + 27000)
        assert compta.solde("701") == D(-250000)
        compta.assert_balance_equilibree()

    def test_totaux_facture_arrondis(self, compta):
        cli = compta.tiers()
        f = compta.facture(cli, emettre=False, lignes=[
            {"designation": "A", "quantite": 3, "prix_unitaire_ht": "33.33"}])
        # société en F CFA : pas de centimes (99,99 -> 100)
        assert D(f["total_ht"]) == D("100")
        assert D(f["total_tva"]) == D("18")
        assert D(f["total_ttc"]) == D("118")

    def test_avoir_corrige_la_tva_collectee(self, compta):
        compta.exercice()
        cli = compta.tiers()
        f = compta.facture(cli)
        r = compta.c.post("/api/avoirs", headers=compta.h, json={
            "facture_origine_id": f["id"], "date_avoir": "2026-04-01T00:00:00Z", "motif": "Remise",
            "lignes": [{"designation": "Remise", "quantite": 1, "prix_unitaire_ht": 10000, "montant_ht": 10000,
                        "montant_tva": 1800, "montant_ttc": 11800, "taux_tva_id": compta.tva(18.0)}]})
        assert r.status_code == 201, r.text
        assert compta.c.post(f"/api/avoirs/{r.json()['data']['id']}/emettre", headers=compta.h).status_code == 200
        assert compta.solde("4431") == D(-(18000 - 1800))
        assert compta.solde("701") == D(-(100000 - 10000))
        assert compta.solde("411") == D(118000 - 11800)
        compta.assert_balance_equilibree()

    def test_taux_tva_inconnu_refuse(self, compta):
        cli = compta.tiers()
        r = compta.c.post("/api/factures", headers=compta.h, json={
            "tiers_id": cli, "type": "VENTE", "date_facture": "2026-03-10",
            "lignes": [{"designation": "x", "quantite": 1, "prix_unitaire_ht": 1, "taux_tva_id": 99999}]})
        assert r.status_code in (400, 404, 422)
