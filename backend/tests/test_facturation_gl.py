"""Tests lien facture ↔ écriture GL et sous-comptes tiers — TICKET-008."""
import pytest
from fastapi.testclient import TestClient

import models
from database import get_db
from gl_validation import assert_ecriture_equilibree
from main import app


@pytest.fixture()
def api_client(db, monkeypatch):
    """Client HTTP sans seed PostgreSQL au démarrage (lifespan)."""
    monkeypatch.setattr("main._seed_db", lambda: None)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(api_client, admin_user, db):
    admin_user.is_email_verified = True
    db.commit()
    resp = api_client.post(
        "/api/auth/login",
        json={"email": admin_user.email, "password": "Admin@2024"},
    )
    assert resp.status_code == 200
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def classe_tiers(db):
    c = models.ClasseComptable(numero=4, libelle="Comptes de tiers")
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture()
def classe_produit(db):
    c = models.ClasseComptable(numero=7, libelle="Comptes de produits")
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture()
def comptes_pcg_vente(db, classe_tiers, classe_produit):
    comptes = [
        ("411000", "Clients", models.TypeCompteGeneral.ACTIF, classe_tiers.id),
        ("445700", "TVA collectée", models.TypeCompteGeneral.PASSIF, classe_tiers.id),
        ("706000", "Prestations de services", models.TypeCompteGeneral.PRODUIT, classe_produit.id),
    ]
    created = {}
    for numero, libelle, typ, classe_id in comptes:
        cg = models.CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=classe_id)
        db.add(cg)
        db.flush()
        created[numero] = cg
    db.commit()
    return created


@pytest.fixture()
def journal_vte(db):
    j = models.Journal(code="VTE", libelle="Journal des Ventes", type=models.TypeJournal.VENTES)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@pytest.fixture()
def taux_tva_20(db):
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20 %")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def tiers_client_aux(db, classe_tiers):
    tiers = models.Tiers(
        code="CLI-AUX",
        raison_sociale="Client Auxiliaire SARL",
        type=models.TypeTiers.CLIENT,
    )
    db.add(tiers)
    db.flush()
    aux = models.CompteGeneral(
        numero=f"411{tiers.id:04d}",
        libelle=f"Client {tiers.raison_sociale}",
        type=models.TypeCompteGeneral.ACTIF,
        classe_id=classe_tiers.id,
    )
    db.add(aux)
    db.flush()
    tiers.compte_auxiliaire_id = aux.id
    tiers.compte_client_id = aux.id
    db.commit()
    db.refresh(tiers)
    return tiers, aux


def _creer_facture_brouillon(api_client, auth_headers, tiers_id, taux_tva_id):
    resp = api_client.post(
        "/api/factures",
        headers=auth_headers,
        json={
            "tiers_id": tiers_id,
            "type": "VENTE",
            "date_facture": "2026-03-15T10:00:00Z",
            "lignes": [
                {
                    "designation": "Prestation test",
                    "quantite": "1",
                    "prix_unitaire_ht": "1000",
                    "taux_tva_id": taux_tva_id,
                }
            ],
        },
    )
    assert resp.status_code == 201
    return resp.json()["data"]


class TestEmissionEcritureGL:
    def test_emission_peuple_ecriture_gl_id(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        resp = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["statut"] == "EMISE"
        assert data["ecriture_gl_id"] is not None

        ecriture = db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == data["ecriture_gl_id"]
        ).first()
        assert ecriture is not None
        assert ecriture.reference == f"GL-VTE-{data['numero']}"
        assert_ecriture_equilibree(ecriture.lignes)

    def test_journal_absent_retourne_422(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        resp = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 422
        assert "manquants" in str(resp.json())

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        assert f.statut == "BROUILLON"
        assert f.ecriture_gl_id is None

    def test_compte_absent_retourne_422(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, journal_vte, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        resp = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 422

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        assert f.statut == "BROUILLON"

    def test_tiers_auxiliaire_utilise_sous_compte(
        self, api_client, auth_headers, tiers_client_aux, taux_tva_20, comptes_pcg_vente, journal_vte, db
    ):
        tiers, aux = tiers_client_aux
        facture = _creer_facture_brouillon(api_client, auth_headers, tiers.id, taux_tva_20.id)
        resp = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 200

        ecriture_id = resp.json()["data"]["ecriture_gl_id"]
        lignes = (
            db.query(models.LigneEcriture)
            .filter(models.LigneEcriture.ecriture_id == ecriture_id)
            .all()
        )
        comptes_ids = {l.compte_id for l in lignes}
        assert aux.id in comptes_ids


class TestAnnulationFacture:
    def test_annulation_brouillon_sans_ecriture(self, api_client, auth_headers, sample_tiers, taux_tva_20, db):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        resp = api_client.patch(f"/api/factures/{facture['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 200

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        assert f.statut == "ANNULEE"
        assert f.ecriture_gl_id is None
        assert db.query(models.EcritureGrandLivre).count() == 0

    def test_annulation_emise_supprime_ecriture(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        emettre = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        ecriture_id = emettre.json()["data"]["ecriture_gl_id"]

        resp = api_client.patch(f"/api/factures/{facture['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 200

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        assert f.statut == "ANNULEE"
        assert f.ecriture_gl_id is None
        assert db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == ecriture_id
        ).first() is None

    def test_annulation_emise_locked_refusee(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        emettre = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        ecriture_id = emettre.json()["data"]["ecriture_gl_id"]

        ecriture = db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == ecriture_id
        ).first()
        ecriture.is_locked = True
        db.commit()

        resp = api_client.patch(f"/api/factures/{facture['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 400
        assert "période clôturée" in resp.json()["message"].lower() or "clôturée" in str(resp.json())

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        assert f.statut == "EMISE"

    def test_annulation_payee_refusee(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte, db
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)

        db.expire_all()
        f = db.query(models.Facture).filter(models.Facture.id == facture["id"]).first()
        f.statut = "PAYEE"
        db.commit()

        resp = api_client.patch(f"/api/factures/{facture['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 400
        assert "payée" in resp.json()["message"].lower()


class TestNavigationFactureGL:
    def test_get_facture_include_ecriture(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)

        resp = api_client.get(
            f"/api/factures/{facture['id']}?include=ecriture",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["ecriture_gl_id"] is not None
        assert data["ecriture"] is not None
        assert data["ecriture"]["reference"].startswith("GL-VTE-")

    def test_get_ecriture_inclut_facture_id(
        self, api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte
    ):
        facture = _creer_facture_brouillon(api_client, auth_headers, sample_tiers.id, taux_tva_20.id)
        emettre = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
        ecriture_id = emettre.json()["data"]["ecriture_gl_id"]

        resp = api_client.get(f"/api/grand-livre/{ecriture_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["facture_id"] == facture["id"]


class TestTiersAuxiliaireAuto:
    def test_creation_tiers_auto_auxiliaire(
        self, api_client, auth_headers, classe_tiers, comptes_pcg_vente, db
    ):
        resp = api_client.post(
            "/api/tiers",
            headers=auth_headers,
            json={
                "code": "CLI-AUTO",
                "raison_sociale": "Auto Client SA",
                "type": "CLIENT",
            },
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["compte_auxiliaire_id"] is not None
        assert data["compte_client_id"] is not None

        compte = db.query(models.CompteGeneral).filter(
            models.CompteGeneral.id == data["compte_auxiliaire_id"]
        ).first()
        assert compte.numero == f"411{data['id']:04d}"
