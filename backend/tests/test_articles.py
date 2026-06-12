"""Tests Epic 7 — catalogue articles (TICKET-158)."""
import pytest

import models


@pytest.fixture()
def sample_tva(db):
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20%")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def sample_article(db, sample_tva):
    article = models.Article(
        code="SRV-TEST",
        designation="Prestation de test",
        type=models.TypeArticle.SERVICE,
        prix_unitaire_ht="100.0000",
        taux_tva_id=sample_tva.id,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


class TestArticlesCRUD:
    def test_create_article(self, client, auth_headers, sample_tva):
        resp = client.post("/api/articles", headers=auth_headers, json={
            "code": "srv-conseil",
            "designation": "Conseil",
            "type": "SERVICE",
            "prix_unitaire_ht": 650,
            "taux_tva_id": sample_tva.id,
        })
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["code"] == "SRV-CONSEIL"  # normalisé en majuscules
        assert data["is_active"] is True

    def test_create_code_duplique(self, client, auth_headers, sample_article, sample_tva):
        resp = client.post("/api/articles", headers=auth_headers, json={
            "code": sample_article.code,
            "designation": "Doublon",
            "type": "SERVICE",
            "prix_unitaire_ht": 10,
            "taux_tva_id": sample_tva.id,
        })
        assert resp.status_code == 409
        detail = resp.json().get("message") or resp.json().get("detail", "")
        assert "existe déjà" in str(detail)

    def test_prix_negatif_refuse(self, client, auth_headers, sample_tva):
        resp = client.post("/api/articles", headers=auth_headers, json={
            "code": "SRV-NEG",
            "designation": "Prix négatif",
            "type": "SERVICE",
            "prix_unitaire_ht": -5,
            "taux_tva_id": sample_tva.id,
        })
        assert resp.status_code == 422

    def test_tva_introuvable(self, client, auth_headers):
        resp = client.post("/api/articles", headers=auth_headers, json={
            "code": "SRV-NOTVA",
            "designation": "Sans TVA",
            "type": "SERVICE",
            "prix_unitaire_ht": 10,
            "taux_tva_id": 99999,
        })
        assert resp.status_code == 404

    def test_list_et_recherche(self, client, auth_headers, sample_article):
        resp = client.get("/api/articles?search=SRV-TEST", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] == 1

    def test_update_article(self, client, auth_headers, sample_article):
        resp = client.put(f"/api/articles/{sample_article.id}", headers=auth_headers, json={
            "prix_unitaire_ht": 150,
        })
        assert resp.status_code == 200
        assert float(resp.json()["data"]["prix_unitaire_ht"]) == 150

    def test_delete_article_non_reference(self, client, auth_headers, sample_article):
        resp = client.delete(f"/api/articles/{sample_article.id}", headers=auth_headers)
        assert resp.status_code == 200

    def test_delete_article_reference_desactive(self, client, auth_headers, db, sample_article, sample_tiers):
        devis = models.Devis(
            numero="DEV-TEST-00001",
            tiers_id=sample_tiers.id,
            date_devis=__import__("datetime").datetime(2026, 6, 1),
            date_validite=__import__("datetime").datetime(2026, 7, 1),
            user_id=1,
        )
        db.add(devis)
        db.flush()
        db.add(models.LigneDevis(
            devis_id=devis.id,
            article_id=sample_article.id,
            designation="Ref",
            quantite=1,
            prix_unitaire_ht=10,
            montant_ht=10,
            montant_tva=2,
            montant_ttc=12,
            taux_tva_id=sample_article.taux_tva_id,
        ))
        db.commit()

        resp = client.delete(f"/api/articles/{sample_article.id}", headers=auth_headers)
        assert resp.status_code == 200
        assert "désactivé" in resp.json()["message"]
        db.refresh(sample_article)
        assert sample_article.is_active is False


class TestArticlesPermissions:
    def test_manager_lecture_seule(self, client, db, comptable_user, sample_article):
        # le comptable a articles.read + write mais pas delete
        from auth import ALGORITHM, SECRET_KEY
        from datetime import datetime, timedelta, timezone
        from jose import jwt

        token = jwt.encode(
            {"sub": str(comptable_user.id),
             "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
             "type": "access"},
            SECRET_KEY, algorithm=ALGORITHM,
        )
        headers = {"Authorization": f"Bearer {token}"}

        resp = client.get("/api/articles", headers=headers)
        assert resp.status_code == 200

        resp = client.delete(f"/api/articles/{sample_article.id}", headers=headers)
        assert resp.status_code == 403
