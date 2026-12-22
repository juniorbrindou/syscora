"""Tests TICKET-126 — avoirs (crédit notes)."""
import pytest

import models
from gl_validation import assert_ecriture_equilibree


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
def facture_emise(api_client, auth_headers, sample_tiers, taux_tva_20, comptes_pcg_vente, journal_vte):
    resp = api_client.post(
        "/api/factures",
        headers=auth_headers,
        json={
            "tiers_id": sample_tiers.id,
            "type": "VENTE",
            "date_facture": "2026-03-15T10:00:00Z",
            "lignes": [
                {
                    "designation": "Prestation test",
                    "quantite": "1",
                    "prix_unitaire_ht": "1000",
                    "taux_tva_id": taux_tva_20.id,
                }
            ],
        },
    )
    assert resp.status_code == 201
    facture = resp.json()["data"]
    resp = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
    assert resp.status_code == 200
    return resp.json()["data"]


def _payload_avoir(facture_id, taux_tva_id, montant_ht="500", montant_tva="100", montant_ttc="600"):
    return {
        "facture_origine_id": facture_id,
        "date_avoir": "2026-03-20T10:00:00Z",
        "motif": "Remise commerciale a posteriori",
        "lignes": [
            {
                "designation": "Remise prestation",
                "quantite": "1",
                "prix_unitaire_ht": montant_ht,
                "montant_ht": montant_ht,
                "montant_tva": montant_tva,
                "montant_ttc": montant_ttc,
                "taux_tva_id": taux_tva_id,
            }
        ],
    }


class TestCreationAvoir:
    def test_creation_brouillon(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs",
            headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["statut"] == "BROUILLON"
        assert data["numero_avoir"].startswith("AV-")
        assert data["tiers_id"] == facture_emise["tiers_id"]
        assert float(data["montant_ttc"]) == 600.0
        assert len(data["lignes"]) == 1

    def test_facture_inexistante_404(self, api_client, auth_headers, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs",
            headers=auth_headers,
            json=_payload_avoir(99999, taux_tva_20.id),
        )
        assert resp.status_code == 404

    def test_facture_brouillon_refusee(self, api_client, auth_headers, sample_tiers, taux_tva_20):
        resp = api_client.post(
            "/api/factures",
            headers=auth_headers,
            json={
                "tiers_id": sample_tiers.id,
                "type": "VENTE",
                "date_facture": "2026-03-15T10:00:00Z",
                "lignes": [{
                    "designation": "P", "quantite": "1",
                    "prix_unitaire_ht": "100", "taux_tva_id": taux_tva_20.id,
                }],
            },
        )
        facture = resp.json()["data"]
        resp = api_client.post(
            "/api/avoirs",
            headers=auth_headers,
            json=_payload_avoir(facture["id"], taux_tva_20.id),
        )
        assert resp.status_code == 400

    def test_depassement_montant_422(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs",
            headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id,
                                montant_ht="5000", montant_tva="1000", montant_ttc="6000"),
        )
        assert resp.status_code == 422


class TestEmissionAvoir:
    def test_emission_genere_ecriture_inverse(self, api_client, auth_headers, facture_emise, taux_tva_20, db):
        resp = api_client.post(
            "/api/avoirs",
            headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]

        resp = api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["statut"] == "EMIS"
        assert data["ecriture_gl_id"] is not None

        ecriture = db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == data["ecriture_gl_id"]
        ).first()
        assert ecriture is not None
        assert ecriture.reference == f"GL-VTE-{data['numero_avoir']}"
        assert_ecriture_equilibree(ecriture.lignes)

        # Sens inverse : le client est au crédit
        ligne_client = [l for l in ecriture.lignes if float(l.credit) == 600.0]
        assert len(ligne_client) == 1

    def test_double_emission_refusee(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        resp = api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        assert resp.status_code == 400


class TestCycleVieAvoir:
    def test_modification_brouillon(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        resp = api_client.put(
            f"/api/avoirs/{avoir['id']}", headers=auth_headers,
            json={"motif": "Motif corrigé"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["motif"] == "Motif corrigé"

    def test_modification_emis_refusee(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        resp = api_client.put(
            f"/api/avoirs/{avoir['id']}", headers=auth_headers,
            json={"motif": "Interdit"},
        )
        assert resp.status_code == 400

    def test_suppression_brouillon(self, api_client, auth_headers, facture_emise, taux_tva_20, db):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        resp = api_client.delete(f"/api/avoirs/{avoir['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert db.query(models.Avoir).filter(models.Avoir.id == avoir["id"]).first() is None

    def test_annulation_emis_contrepasse_ecriture(self, api_client, auth_headers, facture_emise, taux_tva_20, db):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        emis = api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        ecriture_id = emis.json()["data"]["ecriture_gl_id"]

        resp = api_client.post(f"/api/avoirs/{avoir['id']}/annuler", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["statut"] == "ANNULE"
        original = db.get(models.EcritureGrandLivre, ecriture_id)
        assert original is not None
        assert db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.libelle.like(f"Annulation de {original.reference} %")
        ).count() == 1

    def test_liste_avoirs_facture(self, api_client, auth_headers, facture_emise, taux_tva_20):
        api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        resp = api_client.get(f"/api/avoirs/facture/{facture_emise['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 1


class TestPdfAvoir:
    def test_pdf_avoir_emis(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)

        resp = api_client.get(f"/api/avoirs/{avoir['id']}/pdf", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content.startswith(b"%PDF")

    def test_pdf_brouillon_refuse(self, api_client, auth_headers, facture_emise, taux_tva_20):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=_payload_avoir(facture_emise["id"], taux_tva_20.id),
        )
        avoir = resp.json()["data"]
        resp = api_client.get(f"/api/avoirs/{avoir['id']}/pdf", headers=auth_headers)
        assert resp.status_code == 400
