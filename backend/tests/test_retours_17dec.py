"""Non-régression des retours de test du 17 déc. : bilan, balance, tableau de bord, Grand livre, devise."""
from decimal import Decimal

import models
from models import CompteGeneral, TypeCompteGeneral


def _comptes(db):
    classes = {}
    for n in (4, 5, 6, 7):
        c = models.ClasseComptable(numero=n, libelle=f"Classe {n}")
        db.add(c)
        db.flush()
        classes[n] = c
    spec = [
        ("411", "Clients", TypeCompteGeneral.ACTIF, 4),
        ("521", "Banque", TypeCompteGeneral.ACTIF, 5),
        ("601", "Achats", TypeCompteGeneral.CHARGE, 6),
        ("706", "Prestations", TypeCompteGeneral.PRODUIT, 7),
    ]
    out = {}
    for numero, libelle, typ, cl in spec:
        c = CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=classes[cl].id)
        db.add(c)
        db.flush()
        out[numero] = c
    db.commit()
    return out


def _ecriture(client, headers, journal_id, date, lignes, libelle="Test"):
    resp = client.post("/api/grand-livre", headers=headers, json={
        "date_ecriture": date, "libelle": libelle, "journal_id": journal_id,
        "lignes": [{"compte_id": c, "debit": d, "credit": cr} for c, d, cr in lignes],
    })
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


class TestRapportsCoherents:
    def _jeu(self, client, headers, db, journal):
        c = _comptes(db)
        # vente 1180 au 30/12 (fin d'exercice), achat 400 réglé en banque
        _ecriture(client, headers, journal.id, "2026-12-30T00:00:00Z", [(c["411"].id, 1180, 0), (c["706"].id, 0, 1180)])
        _ecriture(client, headers, journal.id, "2026-03-10T00:00:00Z", [(c["601"].id, 400, 0), (c["521"].id, 0, 400)])
        return c

    def test_balance_va_jusqu_au_31_decembre(self, client, auth_headers, sample_journal, db):
        self._jeu(client, auth_headers, db, sample_journal)
        data = client.get("/api/rapports/balance?exercice=2026", headers=auth_headers).json()["data"]
        assert data["date_fin"] == "2026-12-31"
        assert Decimal(data["total_debit"]) == Decimal(data["total_credit"]) == Decimal("1580")

    def test_ecriture_du_31_decembre_prise_en_compte(self, client, auth_headers, sample_journal, db):
        c = _comptes(db)
        _ecriture(client, auth_headers, sample_journal.id, "2026-12-31T00:00:00Z", [(c["411"].id, 100, 0), (c["706"].id, 0, 100)])
        data = client.get("/api/rapports/balance?exercice=2026", headers=auth_headers).json()["data"]
        assert Decimal(data["total_debit"]) == Decimal("100")

    def test_bilan_equilibre(self, client, auth_headers, sample_journal, db):
        self._jeu(client, auth_headers, db, sample_journal)
        data = client.get("/api/rapports/bilan?exercice=2026", headers=auth_headers).json()["data"]
        assert Decimal(data["total_actif"]) == Decimal(data["total_passif"])
        # actif : clients 1180 ; passif : banque créditrice 400 + résultat 780
        assert Decimal(data["total_actif"]) == Decimal("1180")
        libelles = [l["compte_libelle"] for l in data["passif"][0]["lignes"]]
        assert any("Résultat" in l for l in libelles)

    def test_bilan_perte_au_passif_en_negatif(self, client, auth_headers, sample_journal, db):
        c = _comptes(db)
        _ecriture(client, auth_headers, sample_journal.id, "2026-03-10T00:00:00Z", [(c["601"].id, 500, 0), (c["521"].id, 0, 500)])
        data = client.get("/api/rapports/bilan?exercice=2026", headers=auth_headers).json()["data"]
        actif = data["actif"][0]["lignes"]
        passif = data["passif"][0]["lignes"]
        assert not any("Résultat" in l["compte_libelle"] for l in actif)
        perte = [l for l in passif if "perte" in l["compte_libelle"]]
        assert len(perte) == 1 and Decimal(perte[0]["montant"]) == Decimal("-500")
        assert Decimal(data["total_actif"]) == Decimal(data["total_passif"]) == Decimal("0")

    def test_dashboard_identique_a_la_balance(self, client, auth_headers, sample_journal, db):
        self._jeu(client, auth_headers, db, sample_journal)
        kpis = client.get("/api/dashboard/kpis?annee=2026", headers=auth_headers).json()["data"]
        resultat = client.get("/api/rapports/resultat?exercice=2026", headers=auth_headers).json()["data"]
        assert kpis["total_produits"] == float(resultat["total_produits"]) == 1180.0
        assert kpis["total_charges"] == float(resultat["total_charges"]) == 400.0
        assert kpis["resultat"] == float(resultat["resultat_net"]) == 780.0


class TestGrandLivreModifierAnnuler:
    def _creer(self, client, headers, db, journal):
        c = _comptes(db)
        e = _ecriture(client, headers, journal.id, "2026-06-01T00:00:00Z",
                      [(c["411"].id, 100, 0), (c["706"].id, 0, 100)], libelle="TEST Claude")
        return c, e

    def test_modifier(self, client, auth_headers, sample_journal, db):
        c, e = self._creer(client, auth_headers, db, sample_journal)
        resp = client.put(f"/api/grand-livre/{e['id']}", headers=auth_headers, json={
            "date_ecriture": "2026-06-02T00:00:00Z", "libelle": "Modifiée", "journal_id": sample_journal.id,
            "lignes": [{"compte_id": c["411"].id, "debit": 250, "credit": 0},
                       {"compte_id": c["706"].id, "debit": 0, "credit": 250}],
        })
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data["libelle"] == "Modifiée"
        assert sorted(Decimal(l["debit"]) for l in data["lignes"]) == [Decimal("0"), Decimal("250")]

    def test_modifier_refuse_si_deseequilibre(self, client, auth_headers, sample_journal, db):
        c, e = self._creer(client, auth_headers, db, sample_journal)
        resp = client.put(f"/api/grand-livre/{e['id']}", headers=auth_headers, json={
            "date_ecriture": "2026-06-02T00:00:00Z", "libelle": "x", "journal_id": sample_journal.id,
            "lignes": [{"compte_id": c["411"].id, "debit": 250, "credit": 0},
                       {"compte_id": c["706"].id, "debit": 0, "credit": 100}],
        })
        assert resp.status_code == 422

    def test_modifier_refuse_si_verrouillee(self, client, auth_headers, sample_journal, db):
        c, e = self._creer(client, auth_headers, db, sample_journal)
        client.patch(f"/api/grand-livre/{e['id']}/lock", headers=auth_headers)
        resp = client.put(f"/api/grand-livre/{e['id']}", headers=auth_headers, json={
            "date_ecriture": "2026-06-02T00:00:00Z", "libelle": "x", "journal_id": sample_journal.id,
            "lignes": [{"compte_id": c["411"].id, "debit": 1, "credit": 0},
                       {"compte_id": c["706"].id, "debit": 0, "credit": 1}],
        })
        assert resp.status_code == 400

    def test_annuler_par_contrepassation(self, client, auth_headers, sample_journal, db):
        c, e = self._creer(client, auth_headers, db, sample_journal)
        resp = client.post(f"/api/grand-livre/{e['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 201, resp.text
        inverse = resp.json()["data"]
        assert inverse["libelle"].startswith(f"Annulation de {e['reference']}")
        par_compte = {l["compte_id"]: (Decimal(l["debit"]), Decimal(l["credit"])) for l in inverse["lignes"]}
        assert par_compte[c["411"].id] == (Decimal("0"), Decimal("100"))
        assert par_compte[c["706"].id] == (Decimal("100"), Decimal("0"))
        # une seule annulation possible
        assert client.post(f"/api/grand-livre/{e['id']}/annuler", headers=auth_headers).status_code == 400

    def test_supprimer(self, client, auth_headers, sample_journal, db):
        _, e = self._creer(client, auth_headers, db, sample_journal)
        assert client.delete(f"/api/grand-livre/{e['id']}", headers=auth_headers).status_code == 200
        assert client.get(f"/api/grand-livre/{e['id']}", headers=auth_headers).status_code == 404


class TestSocieteDevise:
    def test_contexte_ohada(self, client, auth_headers, db):
        db.add(models.GlobalSetting(key="plan_comptable", value="SYSCOHADA"))
        db.commit()
        data = client.get("/api/parametres-societe/contexte", headers=auth_headers).json()["data"]
        assert data["devise"] == "XOF" and data["symbole"] == "F CFA" and data["decimales"] == 0
        assert data["pays"] == "CI" and data["plan_comptable"] == "SYSCOHADA"

    def test_contexte_pcg(self, client, auth_headers):
        data = client.get("/api/parametres-societe/contexte", headers=auth_headers).json()["data"]
        assert data["devise"] == "EUR" and data["symbole"] == "€"

    def test_societe_sans_siret_ni_tva_ue(self, client, auth_headers):
        resp = client.put("/api/parametres-societe", headers=auth_headers, json={
            "nom": "Ma Société SARL", "adresse": "Abidjan", "rccm": "CI-ABJ-2024-B-12345",
            "numero_contribuable": "1234567 A", "pays": "ci", "devise": "xof",
        })
        assert resp.status_code == 200, resp.text
        d = resp.json()["data"]
        assert d["rccm"] == "CI-ABJ-2024-B-12345" and d["numero_contribuable"] == "1234567 A"
        assert d["pays"] == "CI" and d["devise"] == "XOF" and d["siret"] is None

    def test_tva_syscohada_18(self, db):
        from seeders.orchestrator import _seed_tva
        _seed_tva(db, models.PlanComptable.SYSCOHADA)
        db.commit()
        taux = sorted(float(t.taux) for t in db.query(models.TauxTVA).all())
        assert taux == [0.0, 9.0, 18.0]
