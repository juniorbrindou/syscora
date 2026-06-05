from pdf_service import get_societe_config


class TestParametresSocieteApi:
    def test_get_parametres_societe_admin(self, api_client, auth_headers):
        resp = api_client.get("/api/parametres-societe", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["nom"]
        assert data["siret"]
        assert data["tva_intracom"]

    def test_put_parametres_societe_admin(self, api_client, auth_headers):
        payload = {
            "nom": "ACME Conseil",
            "adresse": "10 avenue des Tests\n75000 Paris",
            "siret": "11122233344455",
            "tva_intracom": "FR11122233344",
            "logo_url": "https://example.com/logo.png",
        }
        resp = api_client.put("/api/parametres-societe", headers=auth_headers, json=payload)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["nom"] == payload["nom"]
        assert data["siret"] == payload["siret"]
        assert data["tva_intracom"] == payload["tva_intracom"]
        assert data["logo_url"] == payload["logo_url"]

    def test_parametres_societe_forbidden_non_admin(self, api_client, comptable_headers):
        resp = api_client.get("/api/parametres-societe", headers=comptable_headers)
        assert resp.status_code == 403


class TestParametresSocietePdfFallback:
    def test_pdf_service_reads_db_before_env(self, db):
        import models

        db.add(
            models.ParametresSociete(
                id=1,
                nom="Societe DB",
                adresse="Adresse DB",
                siret="99988877766655",
                tva_intracom="FR99888777666",
                logo_url=None,
            )
        )
        db.commit()

        societe = get_societe_config(db)
        assert societe["nom"] == "Societe DB"
        assert societe["siret"] == "99988877766655"
        assert societe["tva"] == "FR99888777666"
