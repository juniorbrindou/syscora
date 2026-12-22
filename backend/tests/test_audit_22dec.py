"""Non-régression de l'audit du 22 déc. (défauts B1 à B8 et défauts importants)."""
from decimal import Decimal

import models
from models import CompteGeneral, TypeCompteGeneral as T


def _comptes(db, plan="PCG"):
    spec = [("101000", "Capital", T.PASSIF), ("120000", "Résultat bénéfice", T.PASSIF), ("129000", "Résultat perte", T.PASSIF),
            ("411000", "Clients", T.ACTIF), ("445700", "TVA collectée", T.PASSIF), ("512000", "Banque", T.ACTIF),
            ("607000", "Achats", T.CHARGE), ("706000", "Ventes", T.PRODUIT)]
    out = {}
    for numero, libelle, typ in spec:
        cl = db.query(models.ClasseComptable).filter_by(numero=int(numero[0])).first()
        if not cl:
            cl = models.ClasseComptable(numero=int(numero[0]), libelle=f"Classe {numero[0]}")
            db.add(cl)
            db.flush()
        c = CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=cl.id, chart_of_accounts=plan)
        db.add(c)
        db.flush()
        out[numero] = c
    db.commit()
    return out


def _od(client, h, journal, c, date, debit, credit, montant):
    r = client.post("/api/grand-livre", headers=h, json={"date_ecriture": date, "libelle": "OD", "journal_id": journal.id, "lignes": [
        {"compte_id": c[debit].id, "debit": montant, "credit": 0}, {"compte_id": c[credit].id, "debit": 0, "credit": montant}]})
    assert r.status_code == 201, r.text
    return r.json()["data"]


def _clore(client, h, annee):
    ex = client.post("/api/exercices/", headers=h, json={"annee": annee, "date_debut": f"{annee}-01-01", "date_fin": f"{annee}-12-31"}).json()["data"]
    r = client.post(f"/api/exercices/{ex['id']}/cloture", headers=h)
    assert r.status_code == 200, r.text


def _bilan(client, h, annee):
    d = client.get(f"/api/rapports/bilan?exercice={annee}", headers=h).json()["data"]
    actif = {l["compte_numero"] or "R": Decimal(l["montant"]) for l in d["actif"][0]["lignes"]}
    passif = {l["compte_numero"] or "R": Decimal(l["montant"]) for l in d["passif"][0]["lignes"]}
    return Decimal(d["total_actif"]), Decimal(d["total_passif"]), actif, passif


def test_B1_B2_etats_justes_apres_deux_clotures(client, auth_headers, db, sample_journal):
    c = _comptes(db)
    _od(client, auth_headers, sample_journal, c, "2024-01-05T00:00:00Z", "512000", "101000", 1000)
    _od(client, auth_headers, sample_journal, c, "2024-03-05T00:00:00Z", "607000", "512000", 300)   # perte de 300 en 2024
    _clore(client, auth_headers, 2024)

    cr = client.get("/api/rapports/resultat?exercice=2024", headers=auth_headers).json()["data"]
    assert Decimal(cr["total_charges"]) == 300 and Decimal(cr["resultat_net"]) == -300

    for annee in (2024, 2025):
        actif, passif, a, p = _bilan(client, auth_headers, annee)
        assert actif == passif == 700, (annee, actif, passif)
        assert a == {"512000": 700}
        assert p["101000"] == 1000 and sum(v for k, v in p.items() if k.startswith("12")) == -300 and len(p) == 2

    _od(client, auth_headers, sample_journal, c, "2025-03-05T00:00:00Z", "512000", "706000", 500)
    _clore(client, auth_headers, 2025)
    for annee in (2025, 2026):
        actif, passif, a, p = _bilan(client, auth_headers, annee)
        assert actif == passif == 1200, (annee, actif, passif)

    # chaque écriture d'à-nouveaux est équilibrée
    for e in db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.reference.like("AN-%")):
        assert sum(l.debit for l in e.lignes) == sum(l.credit for l in e.lignes), e.reference
    kpis = client.get("/api/dashboard/kpis?annee=2025", headers=auth_headers).json()["data"]
    assert kpis["total_produits"] == 500


# ── B3 à B6 : annulation, avoirs, reste dû, comptes du règlement ───────────────

def _facture(client, h, db, journal_codes=("VTE", "BNQ", "CAI")):
    c = _comptes(db)
    for numero, role in (("411000", "CLIENT"), ("445700", "TVA_COLLECTEE"), ("512000", "BANQUE")):
        c[numero].system_role = getattr(models.SystemAccountRole, role)
    types = {"VTE": "VENTES", "BNQ": "BANQUE", "CAI": "CAISSE"}
    for code in journal_codes:
        db.add(models.Journal(code=code, libelle=code, type=getattr(models.TypeJournal, types[code])))
    cl = db.query(models.ClasseComptable).filter_by(numero=5).one()
    caisse = CompteGeneral(numero="531000", libelle="Caisse", type=T.ACTIF, classe_id=cl.id, chart_of_accounts="PCG",
                           system_role=models.SystemAccountRole.CAISSE)
    tiers = models.Tiers(code="C-1", raison_sociale="Client", type=models.TypeTiers.CLIENT, email="c@example.com")
    tva = models.TauxTVA(taux=18, libelle="TVA 18 %")
    db.add_all([caisse, tiers, tva])
    db.flush()
    banque = models.CompteBancaire(code="B1", libelle="Banque", compte_gl_id=c["512000"].id)
    db.add(banque)
    db.commit()

    def creer(prix=1000):
        f = client.post("/api/factures", headers=h, json={"tiers_id": tiers.id, "type": "VENTE", "date_facture": "2026-06-01T00:00:00Z",
                        "lignes": [{"designation": "P", "quantite": 1, "prix_unitaire_ht": prix, "taux_tva_id": tva.id}]}).json()["data"]
        r = client.patch(f"/api/factures/{f['id']}/emettre", headers=h)
        assert r.status_code == 200, r.text
        return r.json()["data"]

    def payer(f, montant, mode="VIREMENT"):
        return client.post(f"/api/factures/{f['id']}/paiements", headers=h, json={
            "montant": montant, "date_paiement": "2026-06-10T00:00:00Z", "mode": mode, "compte_bancaire_id": banque.id})

    def avoir(f, ht):
        a = client.post("/api/avoirs", headers=h, json={"facture_origine_id": f["id"], "date_avoir": "2026-06-05", "motif": "Retour",
                        "lignes": [{"designation": "P", "quantite": 1, "prix_unitaire_ht": ht, "montant_ht": ht,
                                    "montant_tva": ht * 0.18, "montant_ttc": ht * 1.18, "taux_tva_id": tva.id}]})
        assert a.status_code == 201, a.text
        return a.json()["data"]["id"], client.post(f"/api/avoirs/{a.json()['data']['id']}/emettre", headers=h)

    return creer, payer, avoir


def test_B3_facture_avec_reglement_non_annulable_et_annulation_contrepassee(client, auth_headers, db):
    creer, payer, _ = _facture(client, auth_headers, db)
    f = creer()
    r = payer(f, 500)
    assert r.status_code == 201, r.text
    assert client.patch(f"/api/factures/{f['id']}/annuler", headers=auth_headers).status_code == 400
    # le règlement supprimé reste au grand livre, avec son inverse
    avant = db.query(models.EcritureGrandLivre).count()
    assert client.delete(f"/api/paiements/{r.json()['data']['id']}", headers=auth_headers).status_code == 200
    assert db.query(models.EcritureGrandLivre).count() == avant + 1
    assert client.patch(f"/api/factures/{f['id']}/annuler", headers=auth_headers).status_code == 200
    assert db.query(models.EcritureGrandLivre).count() == avant + 2
    lignes = db.query(models.LigneEcriture).all()
    solde_client = sum(l.debit - l.credit for l in lignes if l.compte.numero == "411000")
    assert solde_client == 0


def test_B4_B5_avoirs_cumules_et_reste_du(client, auth_headers, db):
    creer, payer, avoir = _facture(client, auth_headers, db)
    f = creer()
    _, r = avoir(f, 1000)
    assert r.status_code == 200, r.text
    _, r2 = avoir(f, 1000)
    assert r2.status_code == 422
    assert payer(f, 1180).status_code == 400
    g = creer()
    avoir(g, 500)
    assert payer(g, 1180).status_code == 400
    assert payer(g, 590).status_code == 201
    assert client.get(f"/api/factures/{g['id']}", headers=auth_headers).json()["data"]["statut"] == "PAYEE"


def test_B6_reglement_sur_le_plan_actif_et_especes_en_caisse(client, auth_headers, db):
    creer, payer, _ = _facture(client, auth_headers, db)
    for mode, compte, journal in (("VIREMENT", "512000", "BNQ"), ("ESPECES", "531000", "CAI"), ("CB", "512000", "BNQ")):
        r = payer(creer(), 100, mode)
        assert r.status_code == 201, r.text
        e = db.get(models.EcritureGrandLivre, r.json()["data"]["ecriture_gl_id"])
        assert [l.compte.numero for l in e.lignes if l.debit] == [compte]
        assert e.journal.code == journal


# ── B8 et défauts importants ───────────────────────────────────────────────────

def test_B8_superadmin_en_point_local_accepte_par_le_schema():
    from routers.admin.superadmin import SuperadminLoginRequest
    assert SuperadminLoginRequest(email="superadmin@syscora.local", password="x").email.endswith(".local")


def test_date_lointaine_refusee(client, auth_headers, db, sample_journal):
    c = _comptes(db)
    r = client.post("/api/grand-livre", headers=auth_headers, json={"date_ecriture": "2099-01-01T00:00:00Z", "libelle": "x", "journal_id": sample_journal.id,
        "lignes": [{"compte_id": c["512000"].id, "debit": 1, "credit": 0}, {"compte_id": c["101000"].id, "debit": 0, "credit": 1}]})
    assert r.status_code == 400


def test_franc_cfa_sans_centimes(client, auth_headers, db):
    db.add(models.GlobalSetting(key="plan_comptable", value="SYSCOHADA"))
    tiers = models.Tiers(code="C-9", raison_sociale="Client", type=models.TypeTiers.CLIENT)
    tva = models.TauxTVA(taux=18, libelle="TVA 18 %")
    db.add_all([tiers, tva])
    db.commit()
    f = client.post("/api/factures", headers=auth_headers, json={"tiers_id": tiers.id, "type": "VENTE", "date_facture": "2026-06-01T00:00:00Z",
        "lignes": [{"designation": "P", "quantite": 1, "prix_unitaire_ht": 1001, "taux_tva_id": tva.id}]}).json()["data"]
    assert Decimal(f["total_tva"]) == 180 and Decimal(f["total_ttc"]) == 1181
