"""Intégration — scénario 8 (import de relevés, doublons, rapprochement)."""
from pathlib import Path

FIX = Path(__file__).resolve().parent.parent / "fixtures"


def _upload(compta, compte_id, fmt, nom, contenu):
    return compta.c.post(f"/api/comptes-bancaires/{compte_id}/import-{fmt}", headers=compta.h,
                         files={"file": (nom, contenu, "application/octet-stream")})


class TestImportReleves:
    def test_csv_importe_puis_doublons_ignores(self, compta):
        banque = compta.banque()
        csv = "date_operation;libelle;montant;sens;reference_banque\n2026-03-01;Virement client;1000,00;CREDIT;R1\n2026-03-02;Frais;15,50;DEBIT;R2\n"
        r = _upload(compta, banque, "csv", "rel.csv", csv)
        assert r.status_code == 200, r.text
        assert r.json()["data"]["imported"] == 2

        r = _upload(compta, banque, "csv", "rel.csv", csv)
        assert r.json()["data"]["imported"] == 0 and r.json()["data"]["skipped"] == 2

        tx = compta.c.get(f"/api/comptes-bancaires/{banque}/transactions", headers=compta.h).json()
        assert len(tx["data"]) == 2

    def test_mt940(self, compta):
        banque = compta.banque()
        r = _upload(compta, banque, "mt940", "rel.sta", (FIX / "sample.mt940").read_bytes())
        assert r.status_code == 200, r.text
        assert r.json()["data"]["imported"] == 2

    def test_ofx(self, compta):
        banque = compta.banque()
        r = _upload(compta, banque, "ofx", "rel.ofx", (FIX / "sample.ofx").read_bytes())
        assert r.status_code == 200, r.text
        assert r.json()["data"]["imported"] >= 1

    def test_fichier_invalide_refuse(self, compta):
        banque = compta.banque()
        assert _upload(compta, banque, "csv", "vide.csv", "").status_code in (400, 422)
        assert _upload(compta, banque, "ofx", "x.ofx", "pas un ofx").status_code in (400, 422)

    def test_compte_bancaire_inconnu(self, compta):
        assert _upload(compta, 9999, "csv", "a.csv", "date_operation,libelle,montant,sens\n2026-01-01,x,1,CREDIT\n").status_code == 404


class TestRapprochement:
    def test_paiement_client_rapproche_automatiquement(self, compta):
        compta.exercice()
        cli, banque = compta.tiers(), compta.banque()
        f = compta.facture(cli)
        assert compta.payer(f["id"], banque, 118000, date="2026-03-20").status_code == 201

        csv = f"date_operation;libelle;montant;sens;reference_banque\n2026-03-20;Règlement facture {f['numero']};118000,00;CREDIT;BQ1\n"
        assert _upload(compta, banque, "csv", "rel.csv", csv).status_code == 200

        r = compta.c.post(f"/api/comptes-bancaires/{banque}/rapprochement/suggestions", headers=compta.h, json={})
        assert r.status_code == 200, r.text
        sugg = r.json()["data"]
        assert sugg, "une suggestion de rapprochement était attendue"
