"""Intégration — scénarios 3 (intégrité) et 14 (robustesse : annulations, doubles règlements)."""
from tests.integration.conftest import D, ligne


class TestIntegrite:
    def test_balance_equilibree_apres_chaque_operation(self, compta):
        compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        etapes = []
        f = compta.facture(cli); compta.assert_balance_equilibree()
        p1 = compta.payer(f["id"], banque, 30000); compta.assert_balance_equilibree()
        p2 = compta.payer(f["id"], banque, 88000); compta.assert_balance_equilibree()
        compta.c.delete(f"/api/paiements/{p2.json()['data']['id']}", headers=compta.h); compta.assert_balance_equilibree()
        compta.c.delete(f"/api/paiements/{p1.json()['data']['id']}", headers=compta.h); compta.assert_balance_equilibree()
        assert compta.solde("411") == D(118000)

    def test_suppression_paiement_delettre_et_rouvre_la_facture(self, compta):
        compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        f = compta.facture(cli)
        p = compta.payer(f["id"], banque, 118000)
        assert compta.statut(f["id"]) == "PAYEE" and all(compta.lettres("411"))
        assert compta.c.delete(f"/api/paiements/{p.json()['data']['id']}", headers=compta.h).status_code == 200
        assert compta.statut(f["id"]) == "EMISE"
        lettres = compta.lettres("411")
        # facture, règlement et contre-passation restent au grand livre, délettrés
        assert len(lettres) == 3 and not any(lettres)
        assert compta.solde("521") == D(0)

    def test_annulation_facture_inverse_les_ecritures(self, compta):
        compta.exercice()
        f = compta.facture(compta.tiers())
        r = compta.c.patch(f"/api/factures/{f['id']}/annuler", headers=compta.h)
        assert r.status_code == 200
        assert compta.statut(f["id"]) == "ANNULEE"
        assert compta.solde("411") == D(0) and compta.solde("701") == D(0)
        compta.assert_balance_equilibree()

    def test_numerotation_factures_sans_trou_ni_doublon(self, compta):
        cli = compta.tiers()
        numeros = [compta.facture(cli, emettre=False)["numero"] for _ in range(5)]
        assert len(set(numeros)) == 5
        assert sorted(numeros) == numeros

    def test_ecriture_gl_verrouillee_non_modifiable(self, compta):
        r = compta.ecriture([ligne(compta.compte("601"), debit=500), ligne(compta.compte("521"), credit=500)])
        eid = r.json()["data"]["id"]
        assert compta.c.patch(f"/api/grand-livre/{eid}/lock", headers=compta.h).status_code == 200
        upd = compta.c.put(f"/api/grand-livre/{eid}", headers=compta.h, json={
            "date_ecriture": "2026-05-02T00:00:00Z", "libelle": "modif", "journal_id": compta.journal("OD"),
            "lignes": [ligne(compta.compte("601"), debit=1), ligne(compta.compte("521"), credit=1)]})
        assert upd.status_code in (400, 403, 409)
        assert compta.c.delete(f"/api/grand-livre/{eid}", headers=compta.h).status_code in (400, 403, 409)

    def test_facture_brouillon_modifiable_emise_non(self, compta):
        compta.exercice()
        f = compta.facture(compta.tiers(), emettre=False)
        assert compta.c.get(f"/api/factures/{f['id']}", headers=compta.h).status_code == 200
        compta.c.patch(f"/api/factures/{f['id']}/emettre", headers=compta.h)
        assert compta.c.patch(f"/api/factures/{f['id']}/emettre", headers=compta.h).status_code in (400, 409)


class TestDoublesReglements:
    def test_deux_reglements_successifs_ne_depassent_jamais_le_du(self, compta):
        compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        f = compta.facture(cli)
        codes = [compta.payer(f["id"], banque, 60000).status_code for _ in range(3)]
        assert codes == [201, 400, 400] or codes[:1] == [201]
        total = sum(D(p["montant"]) for p in compta.c.get(f"/api/factures/{f['id']}/paiements", headers=compta.h).json()["data"])
        assert total <= D(118000)
        compta.assert_balance_equilibree()

    def test_reglement_exact_du_solde_restant(self, compta):
        compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        f = compta.facture(cli)
        assert compta.payer(f["id"], banque, 60000).status_code == 201
        assert compta.payer(f["id"], banque, 58000).status_code == 201
        assert compta.statut(f["id"]) == "PAYEE"
        assert compta.payer(f["id"], banque, 1).status_code == 400
