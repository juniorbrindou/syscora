"""Non-régression des retours de test du 19 déc. (un bloc par point)."""
from datetime import datetime, timezone
from decimal import Decimal

import models
from models import CompteGeneral, TypeCompteGeneral


def _plan_syscohada_actif(db):
    db.add(models.GlobalSetting(key="plan_comptable", value="SYSCOHADA"))
    db.commit()


def _classe(db, numero):
    c = db.query(models.ClasseComptable).filter_by(numero=numero).first()
    if not c:
        c = models.ClasseComptable(numero=numero, libelle=f"Classe {numero}")
        db.add(c)
        db.flush()
    return c


# ── 1. Compte GL (classe 5) listé sous SYSCOHADA ────────────────────────────────

def test_1_comptes_classe_5_du_plan_actif(client, auth_headers, db):
    _plan_syscohada_actif(db)
    c5 = _classe(db, 5)
    for numero, libelle, plan in (("521", "Banques", "SYSCOHADA"), ("512000", "Banque PCG", "PCG"), ("601", "Achats", "SYSCOHADA")):
        db.add(CompteGeneral(numero=numero, libelle=libelle, type=TypeCompteGeneral.ACTIF, classe_id=c5.id, chart_of_accounts=plan))
    db.commit()
    r = client.get("/api/pcg/comptes?prefixe=5&limit=200", headers=auth_headers).json()
    assert [c["numero"] for c in r["data"]] == ["521"]


# ── 2. Rapprochement : banque liée à l'ancien plan, écritures sur le plan actif ─

def test_2_rapprochement_suit_le_plan_actif(client, auth_headers, db, admin_user, sample_journal):
    _plan_syscohada_actif(db)
    c5 = _classe(db, 5)
    c6 = _classe(db, 6)
    ancien = CompteGeneral(numero="512000", libelle="Banque PCG", type=TypeCompteGeneral.ACTIF, classe_id=c5.id, chart_of_accounts="PCG")
    actuel = CompteGeneral(numero="521", libelle="Banques", type=TypeCompteGeneral.ACTIF, classe_id=c5.id,
                           chart_of_accounts="SYSCOHADA", system_role=models.SystemAccountRole.BANQUE)
    charge = CompteGeneral(numero="601", libelle="Achats", type=TypeCompteGeneral.CHARGE, classe_id=c6.id, chart_of_accounts="SYSCOHADA")
    db.add_all([ancien, actuel, charge])
    db.flush()
    banque = models.CompteBancaire(code="BNP-01", libelle="BNP", compte_gl_id=ancien.id)
    db.add(banque)
    e = models.EcritureGrandLivre(reference="GL-T-1", date_ecriture=datetime(2026, 7, 1, tzinfo=timezone.utc), libelle="Virement client ACME",
                                  journal_id=sample_journal.id, user_id=admin_user.id)
    e.lignes = [models.LigneEcriture(compte_id=actuel.id, debit=Decimal("1500"), credit=Decimal("0")),
                models.LigneEcriture(compte_id=charge.id, debit=Decimal("0"), credit=Decimal("1500"))]
    db.add(e)
    db.flush()
    db.add(models.TransactionBancaire(compte_bancaire_id=banque.id, date_operation="2026-07-01", libelle="Virement client ACME",
                                      montant=Decimal("1500"), sens="CREDIT", reference_banque="TX-1"))
    db.commit()

    r = client.post(f"/api/comptes-bancaires/{banque.id}/rapprochement/suggestions", headers=auth_headers, json={}).json()["data"]
    assert len(r["suggestions"]) == 1
    auto = client.post(f"/api/comptes-bancaires/{banque.id}/rapprochement/auto", headers=auth_headers, json={"dry_run": True}).json()["data"]
    assert auto["matched"] == 1


# ── 4. Rapports analytiques : net signé, pas de ligne à 0 avec un solde ────────

def test_4_pnl_analytique_net_signe(client, auth_headers, db, admin_user):
    axe = models.AxeAnalytique(code="CC-X", libelle="Axe X", type=models.TypeAxe.CENTRE_COUT)
    charge = models.CompteAnalytique(code="601X", libelle="Achats", type=models.TypeCompte.CHARGE)
    produit = models.CompteAnalytique(code="701X", libelle="Ventes", type=models.TypeCompte.PRODUIT)
    db.add_all([axe, charge, produit])
    db.flush()
    date = datetime(2026, 7, 10, tzinfo=timezone.utc)
    for ref, cpt, sens, m in (("E1", charge, "DEBIT", 1000), ("E2", charge, "CREDIT", 300),
                              ("E3", produit, "CREDIT", 5000), ("E4", produit, "DEBIT", 200)):
        db.add(models.EcritureAnalytique(reference=ref, date_ecriture=date, libelle=ref, montant=m, sens=models.SensEcriture(sens),
                                         devise="XOF", compte_id=cpt.id, axe_id=axe.id, user_id=admin_user.id))
    db.commit()
    p = "date_debut=2026-01-01T00:00:00Z&date_fin=2026-12-31T00:00:00Z"
    d = client.get(f"/api/rapports/analytique/pnl?{p}", headers=auth_headers).json()["data"]
    lignes = {l["compte_code"]: l for l in d["lignes"]}
    assert Decimal(lignes["601X"]["charges"]) == 700 and Decimal(lignes["601X"]["solde"]) == -700
    assert Decimal(lignes["701X"]["produits"]) == 4800 and Decimal(lignes["701X"]["solde"]) == 4800
    assert Decimal(d["totaux"]["total_charges"]) == 700 and Decimal(d["totaux"]["total_produits"]) == 4800
    assert Decimal(d["totaux"]["resultat_net"]) == 4100
    assert all(Decimal(l["charges"]) != 0 or Decimal(l["produits"]) != 0 for l in d["lignes"])


# ── 6. Suivi budgétaire : budget saisi sous l'ancien plan, grand livre sur le plan actif ───

def test_6_budget_ancien_plan_realise_sur_plan_actif(client, auth_headers, db, admin_user, sample_journal):
    _plan_syscohada_actif(db)
    c6 = _classe(db, 6)
    c5 = _classe(db, 5)
    pcg = CompteGeneral(numero="601000", libelle="Achats PCG", type=TypeCompteGeneral.CHARGE, classe_id=c6.id, chart_of_accounts="PCG")
    ohada = CompteGeneral(numero="601", libelle="Achats OHADA", type=TypeCompteGeneral.CHARGE, classe_id=c6.id, chart_of_accounts="SYSCOHADA")
    banque = CompteGeneral(numero="521", libelle="Banque", type=TypeCompteGeneral.ACTIF, classe_id=c5.id, chart_of_accounts="SYSCOHADA")
    db.add_all([pcg, ohada, banque])
    db.flush()
    e = models.EcritureGrandLivre(reference="GL-B-1", date_ecriture=datetime(2026, 5, 2, tzinfo=timezone.utc), libelle="Achat",
                                  journal_id=sample_journal.id, user_id=admin_user.id)
    e.lignes = [models.LigneEcriture(compte_id=ohada.id, debit=Decimal("400"), credit=Decimal("0")),
                models.LigneEcriture(compte_id=banque.id, debit=Decimal("0"), credit=Decimal("400"))]
    db.add(e)
    b = models.Budget(libelle="Budget Annuel 2026", exercice=2026, type="ANNUEL", user_id=admin_user.id)
    b.lignes = [models.LigneBudget(compte_id=pcg.id, montant_prevu=Decimal("1000"))]
    db.add(b)
    db.commit()
    r = client.get(f"/api/budgets/{b.id}/comparaison", headers=auth_headers)
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert Decimal(d["lignes"][0]["montant_realise"]) == 400


# ── 7. Grand livre : écriture annulée signalée, pagination stable ──────────────

def test_7_annulation_signalee_et_pagination_sans_doublon(client, auth_headers, db, sample_journal):
    c = _comptes_gl(db)
    ids = [_ecr(client, auth_headers, sample_journal.id, c, "2026-03-10T00:00:00Z", 100 + i) for i in range(5)]
    cible = ids[2]
    r = client.post(f"/api/grand-livre/{cible['id']}/annuler", headers=auth_headers)
    assert r.status_code == 201, r.text
    assert client.post(f"/api/grand-livre/{cible['id']}/annuler", headers=auth_headers).status_code == 400

    page1 = client.get("/api/grand-livre?skip=0&limit=3", headers=auth_headers).json()
    page2 = client.get("/api/grand-livre?skip=3&limit=3", headers=auth_headers).json()
    refs1 = [e["reference"] for e in page1["data"]]
    refs2 = [e["reference"] for e in page2["data"]]
    assert not set(refs1) & set(refs2)
    assert len(set(refs1 + refs2)) == 6 and page1["meta"]["total"] == 6

    tout = {e["reference"]: e for e in client.get("/api/grand-livre?limit=50", headers=auth_headers).json()["data"]}
    assert tout[cible["reference"]]["annulee_par"] == r.json()["data"]["reference"]
    assert tout[r.json()["data"]["reference"]]["est_annulation"] is True
    assert tout[ids[0]["reference"]]["annulee_par"] is None


def _comptes_gl(db):
    c6, c5 = _classe(db, 6), _classe(db, 5)
    a = CompteGeneral(numero="601", libelle="Achats", type=TypeCompteGeneral.CHARGE, classe_id=c6.id)
    b = CompteGeneral(numero="521", libelle="Banque", type=TypeCompteGeneral.ACTIF, classe_id=c5.id)
    db.add_all([a, b])
    db.commit()
    return a, b


def _ecr(client, headers, journal_id, comptes, date, montant):
    a, b = comptes
    r = client.post("/api/grand-livre", headers=headers, json={
        "date_ecriture": date, "libelle": f"Achat {montant}", "journal_id": journal_id,
        "lignes": [{"compte_id": a.id, "debit": montant, "credit": 0}, {"compte_id": b.id, "debit": 0, "credit": montant}]})
    assert r.status_code == 201, r.text
    return r.json()["data"]


# ── 8. Factures : un brouillon se modifie, se supprime et se télécharge ─────────

def _brouillon(client, headers, db):
    tiers = models.Tiers(code="C-1", raison_sociale="Client Un", type=models.TypeTiers.CLIENT)
    tva = models.TauxTVA(taux=18, libelle="TVA 18 %")
    db.add_all([tiers, tva])
    db.commit()
    payload = {"tiers_id": tiers.id, "type": "VENTE", "date_facture": "2026-12-19T00:00:00Z",
               "lignes": [{"designation": "Prestation", "quantite": 2, "prix_unitaire_ht": 1000, "taux_tva_id": tva.id}]}
    r = client.post("/api/factures", headers=headers, json=payload)
    assert r.status_code == 201, r.text
    return r.json()["data"], payload, tva


def test_8_brouillon_modifiable_supprimable_telechargeable(client, auth_headers, db):
    f, payload, tva = _brouillon(client, auth_headers, db)
    pdf = client.get(f"/api/factures/{f['id']}/pdf", headers=auth_headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    payload["lignes"][0]["quantite"] = 3
    r = client.put(f"/api/factures/{f['id']}", headers=auth_headers, json=payload)
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["numero"] == f["numero"] and Decimal(d["total_ht"]) == 3000 and Decimal(d["total_ttc"]) == 3540

    assert client.delete(f"/api/factures/{f['id']}", headers=auth_headers).status_code == 200
    assert client.get(f"/api/factures/{f['id']}", headers=auth_headers).status_code == 404


def test_8_facture_emise_non_modifiable_ni_supprimable(client, auth_headers, db, admin_user):
    f, payload, _ = _brouillon(client, auth_headers, db)
    db.query(models.Facture).filter_by(id=f["id"]).update({"statut": "EMISE"})
    db.commit()
    assert client.put(f"/api/factures/{f['id']}", headers=auth_headers, json=payload).status_code == 400
    assert client.delete(f"/api/factures/{f['id']}", headers=auth_headers).status_code == 400


# ── 9. Devis : seuls les clients (et les tiers « les deux ») sont proposés ─────

def test_9_filtre_role_client(client, auth_headers, db):
    for code, typ in (("C1", "CLIENT"), ("F1", "FOURNISSEUR"), ("B1", "LES_DEUX")):
        db.add(models.Tiers(code=code, raison_sociale=code, type=models.TypeTiers(typ)))
    db.commit()
    codes = lambda q: sorted(t["code"] for t in client.get(f"/api/tiers?{q}", headers=auth_headers).json()["data"])  # noqa: E731
    assert codes("role=CLIENT") == ["B1", "C1"]
    assert codes("role=FOURNISSEUR") == ["B1", "F1"]
    assert codes("") == ["B1", "C1", "F1"]


# ── 11. Règles de répartition : la simulation explique l'absence d'écriture éligible ─

def test_11_simulation_vide_expliquee(client, auth_headers, db, admin_user):
    axe = models.AxeAnalytique(code="CC-1", libelle="Axe", type=models.TypeAxe.CENTRE_COUT)
    cpt = models.CompteAnalytique(code="601", libelle="Achats", type=models.TypeCompte.CHARGE)
    db.add_all([axe, cpt])
    db.commit()
    regle = client.post("/api/regles-repartition", headers=auth_headers, json={
        "libelle": "Règle 613", "type_cle": "FIXE", "compte_prefix": "613", "is_active": True,
        "lignes": [{"axe_id": axe.id, "pourcentage": 100}]})
    assert regle.status_code == 201, regle.text
    r = client.post(f"/api/regles-repartition/{regle.json()['data']['id']}/simuler", headers=auth_headers, json={})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["nb_traitees"] == 0
    assert any("613" in w for w in d["warnings"])
