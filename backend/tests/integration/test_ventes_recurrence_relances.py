"""Intégration — scénario 12 (devis → facture, factures récurrentes, relances)."""
from datetime import datetime, timedelta, timezone

from tests.integration.conftest import D


def _devis(compta, tiers):
    now = datetime.now(timezone.utc)
    r = compta.c.post("/api/devis", headers=compta.h, json={
        "tiers_id": tiers, "date_devis": now.isoformat(), "date_validite": (now + timedelta(days=30)).isoformat(),
        "lignes": [{"designation": "Étude", "quantite": 2, "prix_unitaire_ht": 25000, "taux_tva_id": compta.tva(18.0)}]})
    assert r.status_code == 201, r.text
    return r.json()["data"]["id"]


class TestDevis:
    def test_workflow_complet_et_conversion_unique(self, compta):
        compta.exercice(datetime.now(timezone.utc).year)
        cli = compta.tiers()
        did = _devis(compta, cli)

        # conversion impossible tant que le devis n'est pas accepté
        assert compta.c.post(f"/api/devis/{did}/convertir", headers=compta.h).status_code == 422
        assert compta.c.post(f"/api/devis/{did}/envoyer", headers=compta.h).status_code == 200
        assert compta.c.post(f"/api/devis/{did}/accepter", headers=compta.h).status_code == 200

        r = compta.c.post(f"/api/devis/{did}/convertir", headers=compta.h)
        assert r.status_code in (200, 201), r.text
        facture = r.json()["data"]
        assert D(facture["total_ht"]) == D(50000) and D(facture["total_ttc"]) == D(59000)

        # pas de double conversion
        assert compta.c.post(f"/api/devis/{did}/convertir", headers=compta.h).status_code == 409
        assert compta.c.get(f"/api/devis/{did}/pdf", headers=compta.h).content[:4] == b"%PDF"

    def test_devis_refuse_ne_se_convertit_pas(self, compta):
        did = _devis(compta, compta.tiers())
        compta.c.post(f"/api/devis/{did}/envoyer", headers=compta.h)
        assert compta.c.post(f"/api/devis/{did}/refuser", headers=compta.h).status_code == 200
        assert compta.c.post(f"/api/devis/{did}/convertir", headers=compta.h).status_code == 422


class TestFacturesRecurrentes:
    def _modele(self, compta, tiers, periodicite="MENSUELLE"):
        r = compta.c.post("/api/factures-recurrentes", headers=compta.h, json={
            "libelle": "Abonnement", "tiers_id": tiers, "periodicite": periodicite, "jour_emission": 1,
            "date_debut": "2026-01-01T00:00:00Z",
            "lignes": [{"designation": "Abonnement", "quantite": 1, "prix_unitaire_ht": 10000, "taux_tva_id": compta.tva(18.0)}]})
        assert r.status_code == 201, r.text
        return r.json()["data"]["id"]

    def test_generation_manuelle_avance_l_echeance(self, compta):
        compta.exercice()
        mid = self._modele(compta, compta.tiers())
        avant = compta.c.get(f"/api/factures-recurrentes/{mid}", headers=compta.h).json()["data"]
        r = compta.c.post(f"/api/factures-recurrentes/{mid}/generer", headers=compta.h)
        assert r.status_code in (200, 201), r.text
        apres = compta.c.get(f"/api/factures-recurrentes/{mid}", headers=compta.h).json()["data"]
        assert apres["prochaine_emission"] > avant["prochaine_emission"]

    def test_pause_et_reprise(self, compta):
        mid = self._modele(compta, compta.tiers())
        a = compta.c.post(f"/api/factures-recurrentes/{mid}/toggle", headers=compta.h).json()["data"]["is_active"]
        b = compta.c.post(f"/api/factures-recurrentes/{mid}/toggle", headers=compta.h).json()["data"]["is_active"]
        assert a != b

    def test_generation_planifiee_n_emet_qu_une_fois(self, compta, db):
        from recurrence_service import generer_factures_dues
        compta.exercice()
        mid = self._modele(compta, compta.tiers())
        premiere = generer_factures_dues(db)
        seconde = generer_factures_dues(db)
        assert len(premiere) >= 1 and seconde == []

    def test_modele_sans_ligne_refuse(self, compta):
        r = compta.c.post("/api/factures-recurrentes", headers=compta.h, json={
            "libelle": "x", "tiers_id": compta.tiers(), "periodicite": "MENSUELLE", "date_debut": "2026-01-01T00:00:00Z", "lignes": []})
        assert r.status_code == 422


class TestRelances:
    def _facture_en_retard(self, compta):
        compta.exercice()
        r = compta.c.post("/api/tiers", headers=compta.h, json={
            "code": "CLIR", "raison_sociale": "Client Retard", "type": "CLIENT", "code_pays": "CI",
            "email": "client@yopmail.com", "compte_client_id": compta.compte("411").id})
        tid = r.json()["data"]["id"]
        f = compta.c.post("/api/factures", headers=compta.h, json={
            "tiers_id": tid, "type": "VENTE", "date_facture": "2026-01-10", "date_echeance": "2026-02-10T00:00:00Z",
            "lignes": [{"designation": "x", "quantite": 1, "prix_unitaire_ht": 10000, "taux_tva_id": compta.tva(18.0)}]}).json()["data"]
        compta.c.patch(f"/api/factures/{f['id']}/emettre", headers=compta.h)
        return f

    def test_facture_en_retard_listee_et_relance_tracee(self, compta):
        f = self._facture_en_retard(compta)
        retard = compta.c.get("/api/relances/factures-en-retard", headers=compta.h).json()["data"]
        assert any(x["facture_id"] == f["id"] or x.get("id") == f["id"] for x in retard)

        r = compta.c.post("/api/relances", headers=compta.h, json={"facture_id": f["id"], "niveau": 1})
        assert r.status_code == 201, r.text
        assert r.json()["data"]["niveau"] == 1
        hist = compta.c.get(f"/api/relances/tiers/{f['tiers_id']}", headers=compta.h).json()["data"]
        assert len(hist) == 1

    def test_niveau_hors_bornes_ramene_au_maximum(self, compta):
        f = self._facture_en_retard(compta)
        r = compta.c.post("/api/relances", headers=compta.h, json={"facture_id": f["id"], "niveau": 9})
        assert r.status_code == 201 and r.json()["data"]["niveau"] == 3

    def test_facture_brouillon_non_relancable(self, compta):
        compta.exercice()
        f = compta.facture(compta.tiers(), emettre=False)
        assert compta.c.post("/api/relances", headers=compta.h, json={"facture_id": f["id"], "niveau": 1, "email_destinataire": "a@yopmail.com"}).status_code == 400

    def test_templates_trois_niveaux(self, compta):
        t = compta.c.get("/api/relances/templates", headers=compta.h).json()["data"]
        assert len(t) == 3
