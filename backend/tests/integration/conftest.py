"""Fixtures d'intégration : une société SYSCOHADA (XOF) prête à comptabiliser, via l'API réelle."""
from decimal import Decimal

import pytest

import models
from seeders.orchestrator import seed_all

ANNEE = 2026


def D(v) -> Decimal:
    return Decimal(str(v))


def ligne(compte, debit=0, credit=0):
    return {"compte_id": compte.id, "debit": debit, "credit": credit}


class Compta:
    """Façade de test : chaque méthode appelle l'API et vérifie le code de retour attendu."""

    def __init__(self, client, headers, db):
        self.c, self.h, self.db = client, headers, db
        self._tiers = {}

    # ── référentiel ────────────────────────────────────────────────────────
    def compte(self, numero):
        cg = self.db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == "SYSCOHADA",
        ).first()
        assert cg, f"compte {numero} absent du plan SYSCOHADA"
        return cg

    def journal(self, code):
        return self.db.query(models.Journal).filter(models.Journal.code == code).one().id

    def tva(self, taux):
        t = self.db.query(models.TauxTVA).filter(models.TauxTVA.taux == taux).first()
        if not t:
            t = models.TauxTVA(taux=taux, libelle=f"TVA {taux} %")
            self.db.add(t)
            self.db.commit()
        return t.id

    # ── actions ────────────────────────────────────────────────────────────
    def exercice(self, annee=ANNEE):
        r = self.c.post("/api/exercices/", headers=self.h, json={
            "annee": annee, "date_debut": f"{annee}-01-01", "date_fin": f"{annee}-12-31"})
        assert r.status_code == 201, r.text
        return r.json()["data"]["id"]

    def tiers(self, code="CLI001", type="CLIENT"):
        if code in self._tiers:
            return self._tiers[code]
        champ = "compte_client_id" if type == "CLIENT" else "compte_fournisseur_id"
        numero = "411" if type == "CLIENT" else "401"
        r = self.c.post("/api/tiers", headers=self.h, json={
            "code": code, "raison_sociale": f"Tiers {code}", "type": type, "code_pays": "CI",
            champ: self.compte(numero).id})
        assert r.status_code == 201, r.text
        self._tiers[code] = r.json()["data"]["id"]
        return self._tiers[code]

    def banque(self, code="BNK1", compte="521"):
        r = self.c.post("/api/comptes-bancaires", headers=self.h, json={
            "code": code, "libelle": f"Banque {code}", "compte_gl_id": self.compte(compte).id})
        assert r.status_code == 201, r.text
        return r.json()["data"]["id"]

    def facture(self, tiers_id, type="VENTE", date="2026-03-10", lignes=None, emettre=True, taux=18.0):
        lignes = lignes or [{"designation": "Prestation", "quantite": 2, "prix_unitaire_ht": 50000}]
        for l in lignes:
            l.setdefault("taux_tva_id", self.tva(taux))
        r = self.c.post("/api/factures", headers=self.h, json={
            "tiers_id": tiers_id, "type": type, "date_facture": date, "lignes": lignes})
        assert r.status_code == 201, r.text
        f = r.json()["data"]
        if emettre:
            e = self.c.patch(f"/api/factures/{f['id']}/emettre", headers=self.h)
            assert e.status_code == 200, e.text
            f = e.json()["data"]
        return f

    def payer(self, facture_id, banque_id, montant, date="2026-03-20", mode="VIREMENT"):
        return self.c.post(f"/api/factures/{facture_id}/paiements", headers=self.h, json={
            "montant": montant, "date_paiement": f"{date}T00:00:00Z", "mode": mode, "compte_bancaire_id": banque_id})

    def ecriture(self, lignes, journal="OD", date="2026-05-02", libelle="Écriture test"):
        return self.c.post("/api/grand-livre", headers=self.h, json={
            "date_ecriture": f"{date}T00:00:00Z", "libelle": libelle, "journal_id": self.journal(journal), "lignes": lignes})

    def statut(self, facture_id):
        return self.c.get(f"/api/factures/{facture_id}", headers=self.h).json()["data"]["statut"]

    def balance(self, annee=ANNEE):
        r = self.c.get("/api/rapports/balance", params={"exercice": annee}, headers=self.h)
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        par_compte = {l["compte_numero"]: l for l in data["lignes"]}
        return data, par_compte

    def solde(self, numero, annee=ANNEE):
        _, b = self.balance(annee)
        if numero not in b:
            return D(0)
        return D(b[numero]["debit_total"]) - D(b[numero]["credit_total"])

    def lettres(self, numero):
        self.db.expire_all()
        return [lg.lettre for lg in self.db.query(models.LigneEcriture).filter(
            models.LigneEcriture.compte_id == self.compte(numero).id).all()]

    def assert_balance_equilibree(self, annee=ANNEE):
        data, _ = self.balance(annee)
        assert D(data["total_debit"]) == D(data["total_credit"]), data


@pytest.fixture()
def compta(client, auth_headers, db, admin_user):
    seed_all(db)
    assert client.put("/api/pcg/plan", headers=auth_headers, json={"plan": "SYSCOHADA"}).status_code == 200
    return Compta(client, auth_headers, db)
