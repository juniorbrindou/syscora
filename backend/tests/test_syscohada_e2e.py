"""Scénario validation SYSCOHADA bout en bout (TICKET-065)."""
from datetime import datetime, timezone
from decimal import Decimal

import models
from seeders.orchestrator import seed_all


class TestSyscohadaEndToEnd:
    def _switch_to_syscohada(self, client, auth_headers, db):
        seed_all(db)

        resp = client.put("/api/pcg/plan", headers=auth_headers, json={"plan": "SYSCOHADA"})
        assert resp.status_code == 200
        assert resp.json()["data"]["plan"] == "SYSCOHADA"

        plan_resp = client.get("/api/pcg/plan", headers=auth_headers)
        assert plan_resp.json()["data"]["plan"] == "SYSCOHADA"

        comptes_resp = client.get("/api/pcg/comptes?limit=200", headers=auth_headers)
        assert comptes_resp.status_code == 200
        numeros = {c["numero"] for c in comptes_resp.json()["data"]}
        assert "601" in numeros
        assert "521" in numeros

    def test_syscohada_gl_ecriture_and_fec_export(
        self, client, auth_headers, db, admin_user, sample_tiers,
    ):
        self._switch_to_syscohada(client, auth_headers, db)

        compte_charge = (
            db.query(models.CompteGeneral)
            .filter(
                models.CompteGeneral.numero == "601",
                models.CompteGeneral.chart_of_accounts == models.PlanComptable.SYSCOHADA.value,
            )
            .first()
        )
        compte_banque = (
            db.query(models.CompteGeneral)
            .filter(
                models.CompteGeneral.numero == "521",
                models.CompteGeneral.chart_of_accounts == models.PlanComptable.SYSCOHADA.value,
            )
            .first()
        )
        journal = db.query(models.Journal).filter(models.Journal.code == "OD").first()
        assert compte_charge and compte_banque and journal

        resp = client.post("/api/grand-livre", headers=auth_headers, json={
            "date_ecriture": "2026-03-15T10:00:00Z",
            "libelle": "Achat SYSCOHADA test",
            "journal_id": journal.id,
            "lignes": [
                {"compte_id": compte_charge.id, "debit": 500.00, "credit": 0},
                {"compte_id": compte_banque.id, "debit": 0, "credit": 500.00},
            ],
        })
        assert resp.status_code == 201

        fec = client.get("/api/rapports/fec?exercice=2026", headers=auth_headers)
        assert fec.status_code == 200
        body = fec.text
        assert "601" in body
        assert "521" in body
        assert "Achat SYSCOHADA test" in body

    def test_syscohada_facture_pdf_with_parametres_societe(
        self, client, auth_headers, db, admin_user, sample_tiers,
    ):
        self._switch_to_syscohada(client, auth_headers, db)

        tva = models.TauxTVA(taux=20.0, libelle="TVA 20 %")
        db.add(tva)
        db.merge(models.ParametresSociete(
            id=1,
            nom="SYSCOHADA Demo SARL",
            adresse="Abidjan, Côte d'Ivoire",
            siret="12345678901234",
            tva_intracom="CI123456789",
            logo_url=None,
        ))
        db.commit()
        db.refresh(tva)

        create = client.post("/api/factures", headers=auth_headers, json={
            "type": "VENTE",
            "tiers_id": sample_tiers.id,
            "date_facture": "2026-04-01T00:00:00Z",
            "date_echeance": "2026-05-01T00:00:00Z",
            "lignes": [{
                "designation": "Prestation SYSCOHADA",
                "quantite": 1,
                "prix_unitaire_ht": 1000,
                "taux_tva_id": tva.id,
            }],
        })
        assert create.status_code == 201
        facture_id = create.json()["data"]["id"]

        emit = client.patch(
            f"/api/factures/{facture_id}/emettre",
            headers=auth_headers,
        )
        assert emit.status_code == 200

        pdf = client.get(f"/api/factures/{facture_id}/pdf", headers=auth_headers)
        assert pdf.status_code == 200
        assert pdf.headers.get("content-type", "").startswith("application/pdf")
        assert pdf.content[:4] == b"%PDF"
        assert len(pdf.content) > 1024

        from pdf_service import get_societe_config

        societe = get_societe_config(db)
        assert societe["nom"] == "SYSCOHADA Demo SARL"
