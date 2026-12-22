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
