"""Intégration — scénarios 6 (plans comptables, devise) et 11 (documents : PDF, FEC, exports)."""
import io

from tests.integration.conftest import D, ligne


class TestPlansComptables:
    def test_contexte_societe_syscohada(self, compta):
        ctx = compta.c.get("/api/parametres-societe/contexte", headers=compta.h).json()["data"]
        assert ctx["plan_comptable"] == "SYSCOHADA" and ctx["devise"] == "XOF" and ctx["decimales"] == 0

    def test_compte_d_un_autre_plan_refuse_au_grand_livre(self, compta):
        from models import CompteGeneral
        pcg = compta.db.query(CompteGeneral).filter(CompteGeneral.chart_of_accounts == "PCG").first()
        assert pcg is not None
        r = compta.ecriture([ligne(pcg, debit=100), ligne(compta.compte("521"), credit=100)])
        assert r.status_code == 422

    def test_bascule_vers_pcg_puis_retour(self, compta):
        assert compta.c.put("/api/pcg/plan", headers=compta.h, json={"plan": "PCG"}).status_code == 200
        assert compta.c.get("/api/pcg/plan", headers=compta.h).json()["data"]["plan"] == "PCG"
        assert compta.c.put("/api/pcg/plan", headers=compta.h, json={"plan": "SYSCOHADA"}).status_code == 200

    def test_plan_inconnu_refuse(self, compta):
        assert compta.c.put("/api/pcg/plan", headers=compta.h, json={"plan": "INVENTE"}).status_code == 422

    def test_comptes_systeme_resolus_par_role(self, compta):
        cfg = compta.c.get("/api/pcg/config", headers=compta.h).json()["data"]
        roles = {i["role"]: i["numero"] for i in cfg["items"]}
        assert roles["CLIENT_COLLECTIF"] == "411" and roles["FOURNISSEUR_COLLECTIF"] == "401"


class TestDocuments:
    def _facture_payee(self, compta):
        compta.exercice()
        f = compta.facture(compta.tiers())
        assert compta.payer(f["id"], compta.banque(), 118000).status_code == 201
        return f

    def test_pdf_facture(self, compta):
        f = self._facture_payee(compta)
        r = compta.c.get(f"/api/factures/{f['id']}/pdf", headers=compta.h)
        assert r.status_code == 200 and r.content[:4] == b"%PDF"
        assert r.headers["content-type"].startswith("application/pdf")

    def test_fec_conforme(self, compta):
        self._facture_payee(compta)
        r = compta.c.get("/api/rapports/fec", params={"exercice": 2026}, headers=compta.h)
        assert r.status_code == 200
        lignes = r.text.strip().splitlines()
        entete = lignes[0].split("|")
        assert entete[:6] == ["JournalCode", "JournalLib", "EcritureNum", "EcritureDate", "CompteNum", "CompteLib"]
        assert len(lignes) > 3
        assert all(len(l.split("|")) == len(entete) for l in lignes)
        debit = sum(D(l.split("|")[entete.index("Debit")].replace(",", ".")) for l in lignes[1:])
        credit = sum(D(l.split("|")[entete.index("Credit")].replace(",", ".")) for l in lignes[1:])
        assert debit == credit

    def test_export_ecritures_et_factures(self, compta):
        self._facture_payee(compta)
        for url in ("/api/factures/export", "/api/ecritures/export"):
            r = compta.c.get(url, headers=compta.h)
            assert r.status_code == 200, (url, r.text[:200])
            assert len(r.content) > 50

    def test_facturx_precontrole(self, compta):
        f = self._facture_payee(compta)
        r = compta.c.get(f"/api/factures/{f['id']}/facturx/verifier", headers=compta.h)
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        assert data["conforme"] is False       # fiche client sans adresse, SIRET ni TVA intracom
        assert any("Adresse du client" in m for m in data["champs_manquants"])

    def test_facture_inconnue_404(self, compta):
        assert compta.c.get("/api/factures/99999/pdf", headers=compta.h).status_code == 404
