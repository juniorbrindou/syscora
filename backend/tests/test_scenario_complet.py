"""Scénario bout en bout (SYSCOHADA, FCFA) : un exercice comptable complet via l'API.

Vente facturée avec TVA 18 % → règlement partiel puis solde (lettrage) → achat → refus des écritures invalides
→ avoir partiel → rapports chiffrés (balance, résultat, bilan, FEC) → clôture de l'exercice.
"""
from decimal import Decimal

import pytest

import models
from seeders.orchestrator import seed_all

ANNEE = 2026


def D(v) -> Decimal:
    return Decimal(str(v))


@pytest.fixture()
def ctx(client, auth_headers, db, admin_user):
    seed_all(db)
    assert client.put("/api/pcg/plan", headers=auth_headers, json={"plan": "SYSCOHADA"}).status_code == 200

    def compte(numero):
        c = db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == "SYSCOHADA",
        ).first()
        assert c, f"compte {numero} absent du plan SYSCOHADA"
        return c

    class C:
        pass

    c = C()
    c.compte = compte
    c.journal = lambda code: db.query(models.Journal).filter(models.Journal.code == code).one().id
    tva = db.query(models.TauxTVA).filter(models.TauxTVA.taux == 18.0).first()
    if not tva:
        tva = models.TauxTVA(taux=18.0, libelle="TVA 18 %")
        db.add(tva)
        db.commit()
    c.tva_id = tva.id
    return c


def _ligne(compte, debit=0, credit=0):
    return {"compte_id": compte.id, "debit": debit, "credit": credit}


class TestScenarioComplet:
    def test_cycle_comptable_complet(self, client, auth_headers, db, ctx):
        # 1. Exercice
        r = client.post("/api/exercices/", headers=auth_headers, json={
            "annee": ANNEE, "date_debut": f"{ANNEE}-01-01", "date_fin": f"{ANNEE}-12-31",
        })
        assert r.status_code == 201
        exercice_id = r.json()["data"]["id"]

        # 2. Tiers + compte bancaire
        r = client.post("/api/tiers", headers=auth_headers, json={
            "code": "CLI001", "raison_sociale": "Client Test SARL", "type": "CLIENT",
            "code_pays": "CI", "compte_client_id": ctx.compte("411").id,
        })
        assert r.status_code == 201
        tiers_id = r.json()["data"]["id"]
        r = client.post("/api/comptes-bancaires", headers=auth_headers, json={
            "code": "BNK1", "libelle": "Banque test", "compte_gl_id": ctx.compte("521").id,
        })
        assert r.status_code == 201
        banque_id = r.json()["data"]["id"]

        # 3. Facture de vente : 2 × 50 000 HT, TVA 18 %
        r = client.post("/api/factures", headers=auth_headers, json={
            "tiers_id": tiers_id, "type": "VENTE", "date_facture": f"{ANNEE}-03-10",
            "lignes": [{"designation": "Prestation", "quantite": 2, "prix_unitaire_ht": 50000, "taux_tva_id": ctx.tva_id}],
        })
        assert r.status_code == 201
        facture = r.json()["data"]
        assert (D(facture["total_ht"]), D(facture["total_tva"]), D(facture["total_ttc"])) == (
            D(100000), D(18000), D(118000))
        assert facture["statut"] == "BROUILLON"
        fid = facture["id"]

        # un règlement avant émission est refusé
        pay = lambda montant, date="2026-03-20", mode="VIREMENT": client.post(
            f"/api/factures/{fid}/paiements", headers=auth_headers,
            json={"montant": montant, "date_paiement": f"{date}T00:00:00Z", "mode": mode, "compte_bancaire_id": banque_id},
        )
        assert pay(1000).status_code == 400

        r = client.patch(f"/api/factures/{fid}/emettre", headers=auth_headers)
        assert r.status_code == 200 and r.json()["data"]["statut"] == "EMISE"
        assert client.get(f"/api/factures/{fid}/pdf", headers=auth_headers).content[:4] == b"%PDF"

        # 4. Règlement partiel puis solde
        assert pay(50000).status_code == 201
        assert client.get(f"/api/factures/{fid}", headers=auth_headers).json()["data"]["statut"] == "EMISE"
        assert pay(70000).status_code == 400   # > restant dû (68 000)
        assert pay(-10).status_code == 422
        assert pay(0).status_code == 422

        r = pay(68000, date="2026-04-05", mode="CHEQUE")
        assert r.status_code == 201
        assert client.get(f"/api/factures/{fid}", headers=auth_headers).json()["data"]["statut"] == "PAYEE"
        assert pay(1).status_code == 400       # facture déjà soldée

        # lettrage automatique : facture + 2 règlements sur le 411
        db.expire_all()
        lignes_411 = db.query(models.LigneEcriture).filter(
            models.LigneEcriture.compte_id == ctx.compte("411").id).all()
        assert len(lignes_411) == 3
        assert all(lg.lettre for lg in lignes_411) and len({lg.lettre for lg in lignes_411}) == 1

        # 5. Achat de 40 000 payé par banque (écriture manuelle au journal d'achats)
        r = client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": f"{ANNEE}-05-02T00:00:00Z", "libelle": "Achat fournitures", "journal_id": ctx.journal("ACH"),
            "lignes": [_ligne(ctx.compte("601"), debit=40000), _ligne(ctx.compte("521"), credit=40000)],
        })
        assert r.status_code == 201

        # 6. Écritures invalides refusées
        bad = lambda lignes: client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": f"{ANNEE}-05-03T00:00:00Z", "libelle": "invalide", "journal_id": ctx.journal("OD"), "lignes": lignes,
        }).status_code
        assert bad([_ligne(ctx.compte("601"), debit=1000), _ligne(ctx.compte("521"), credit=900)]) == 422   # déséquilibrée
        assert bad([_ligne(ctx.compte("601"), debit=-5), _ligne(ctx.compte("521"), credit=-5)]) == 422       # négative
        assert bad([_ligne(ctx.compte("601"), debit=100, credit=100), _ligne(ctx.compte("521"))]) == 422     # 2 côtés
        assert bad([_ligne(ctx.compte("601"), debit=1000)]) == 422                                            # 1 seule ligne

        # 7. Avoir partiel de 10 000 HT (+ 1 800 TVA)
        r = client.post("/api/avoirs", headers=auth_headers, json={
            "facture_origine_id": fid, "date_avoir": f"{ANNEE}-06-01T00:00:00Z", "motif": "Geste commercial",
            "lignes": [{"designation": "Remise", "quantite": 1, "prix_unitaire_ht": 10000, "montant_ht": 10000,
                        "montant_tva": 1800, "montant_ttc": 11800, "taux_tva_id": ctx.tva_id}],
        })
        assert r.status_code == 201
        avoir_id = r.json()["data"]["id"]
        r = client.post(f"/api/avoirs/{avoir_id}/emettre", headers=auth_headers)
        assert r.status_code == 200, r.text

        # 8. Rapports chiffrés
        r = client.get("/api/rapports/balance", params={"exercice": ANNEE}, headers=auth_headers)
        assert r.status_code == 200
        b = r.json()["data"]
        assert D(b["total_debit"]) == D(b["total_credit"])
        par_compte = {l["compte_numero"]: l for l in b["lignes"]}
        assert D(par_compte["701"]["credit_total"]) - D(par_compte["701"]["debit_total"]) == D(90000)   # 100 000 − avoir 10 000
        assert D(par_compte["601"]["debit_total"]) == D(40000)

        r = client.get("/api/rapports/resultat", params={"exercice": ANNEE}, headers=auth_headers).json()["data"]
        assert D(r["total_produits"]) == D(90000)
        assert D(r["total_charges"]) == D(40000)
        assert D(r["resultat_net"]) == D(50000)

        r = client.get("/api/rapports/bilan", params={"exercice": ANNEE}, headers=auth_headers)
        assert r.status_code == 200

        fec = client.get("/api/rapports/fec", params={"exercice": ANNEE}, headers=auth_headers)
        assert fec.status_code == 200 and "Achat fournitures" in fec.text

        kpis = client.get("/api/dashboard/kpis", headers=auth_headers).json()["data"]
        assert D(kpis["total_produits"]) == D(90000) and D(kpis["total_charges"]) == D(40000)

        # 9. Clôture de l'exercice
        r = client.get(f"/api/exercices/{exercice_id}/preview-cloture", headers=auth_headers)
        assert r.status_code == 200, r.text
        r = client.post(f"/api/exercices/{exercice_id}/cloture", headers=auth_headers)
        assert r.status_code == 200, r.text
        assert r.json()["data"]["statut"] == "CLOS"
        assert D(r.json()["data"]["resultat_net"]) == D(50000)

        # écriture sur exercice clos refusée
        r = client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": f"{ANNEE}-12-15T00:00:00Z", "libelle": "Après clôture", "journal_id": ctx.journal("OD"),
            "lignes": [_ligne(ctx.compte("601"), debit=100), _ligne(ctx.compte("521"), credit=100)],
        })
        assert r.status_code in (400, 403, 422)

    def test_sans_authentification(self, client):
        assert client.get("/api/factures").status_code == 401
        assert client.post("/api/grand-livre", json={}).status_code in (401, 403)
