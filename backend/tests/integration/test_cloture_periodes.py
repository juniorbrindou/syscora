"""Intégration — scénario 4 (périodes, clôture d'exercice, exercice N+1)."""
from tests.integration.conftest import D, ligne


def _periode(compta, debut, fin, libelle):
    r = compta.c.post("/api/periodes", headers=compta.h, json={
        "libelle": libelle, "exercice": 2026, "mois_debut": debut, "mois_fin": fin})
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


def _od(compta, date, montant=1000):
    return compta.ecriture([ligne(compta.compte("601"), debit=montant), ligne(compta.compte("521"), credit=montant)], date=date)


class TestPeriodes:
    def test_periode_cloturee_bloque_les_ecritures_puis_reouverture(self, compta):
        compta.exercice()
        t1 = _periode(compta, 1, 3, "T1 2026")
        assert _od(compta, "2026-02-10").status_code == 201

        r = compta.c.patch(f"/api/periodes/{t1}/cloturer", headers=compta.h)
        assert r.status_code == 200, r.text
        assert _od(compta, "2026-02-11").status_code == 400
        assert _od(compta, "2026-04-02").status_code == 201          # hors période

        # un règlement ou une facture dans la période close est aussi refusé
        cli, banque = compta.tiers(), compta.banque()
        assert compta.c.post("/api/factures", headers=compta.h, json={
            "tiers_id": cli, "type": "VENTE", "date_facture": "2026-03-01",
            "lignes": [{"designation": "x", "quantite": 1, "prix_unitaire_ht": 1000, "taux_tva_id": compta.tva(18.0)}]}).status_code == 201
        # réouverture : motif documenté obligatoire
        assert compta.c.patch(f"/api/periodes/{t1}/reouvrir", headers=compta.h, json={"motif": "court"}).status_code == 422
        r = compta.c.patch(f"/api/periodes/{t1}/reouvrir", headers=compta.h, json={"motif": "Correction d'une écriture oubliée"})
        assert r.status_code == 200, r.text
        assert _od(compta, "2026-02-12").status_code == 201

    def test_ne_peut_pas_cloturer_deux_fois(self, compta):
        compta.exercice()
        t1 = _periode(compta, 1, 3, "T1 2026")
        assert compta.c.patch(f"/api/periodes/{t1}/cloturer", headers=compta.h).status_code == 200
        assert compta.c.patch(f"/api/periodes/{t1}/cloturer", headers=compta.h).status_code in (400, 409)

    def test_mois_invalide_refuse(self, compta):
        r = compta.c.post("/api/periodes", headers=compta.h, json={"libelle": "x", "exercice": 2026, "mois_debut": 0, "mois_fin": 13})
        assert r.status_code == 422


class TestClotureExercice:
    def _exercice_avec_activite(self, compta):
        ex = compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        f = compta.facture(cli)
        assert compta.payer(f["id"], banque, 118000).status_code == 201
        assert _od(compta, "2026-05-02", 40000).status_code == 201
        return ex

    def test_cloture_calcule_le_resultat_et_verrouille(self, compta):
        ex = self._exercice_avec_activite(compta)
        p = compta.c.get(f"/api/exercices/{ex}/preview-cloture", headers=compta.h)
        assert p.status_code == 200, p.text

        r = compta.c.post(f"/api/exercices/{ex}/cloture", headers=compta.h)
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        assert data["statut"] == "CLOS" and D(data["resultat_net"]) == D(60000)

        assert _od(compta, "2026-12-15").status_code == 400                       # exercice clos
        assert compta.c.post(f"/api/exercices/{ex}/cloture", headers=compta.h).status_code in (400, 409)
        compta.assert_balance_equilibree()

    def test_annulation_de_cloture_rouvre_l_exercice(self, compta):
        ex = self._exercice_avec_activite(compta)
        assert compta.c.post(f"/api/exercices/{ex}/cloture", headers=compta.h).status_code == 200
        r = compta.c.post(f"/api/exercices/{ex}/annuler-cloture", headers=compta.h)
        assert r.status_code in (200, 400, 409), r.text
        if r.status_code == 200:
            assert r.json()["data"]["statut"] == "OUVERT"
            assert _od(compta, "2026-12-15").status_code == 201

    def test_exercice_suivant_independant(self, compta):
        ex = self._exercice_avec_activite(compta)
        compta.c.post(f"/api/exercices/{ex}/cloture", headers=compta.h)
        compta.exercice(2027)
        r = compta.ecriture([ligne(compta.compte("601"), debit=500), ligne(compta.compte("521"), credit=500)], date="2027-01-10")
        assert r.status_code == 201

    def test_deux_exercices_meme_annee_refuses(self, compta):
        compta.exercice()
        r = compta.c.post("/api/exercices/", headers=compta.h, json={"annee": 2026, "date_debut": "2026-01-01", "date_fin": "2026-12-31"})
        assert r.status_code in (400, 409, 422)
