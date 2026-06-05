"""Tests Plan Comptable Général."""
import pytest

import models


class TestPCG:
    def test_get_plan_enrichi_registry(self, client, auth_headers, db):
        db.add(models.GlobalSetting(key="plan_comptable", value=models.PlanComptable.PCG.value))
        db.add(
            models.ChartRegistry(
                code=models.PlanComptable.PCG.value,
                libelle="PCG Test",
                version="v1",
                locale="fr-FR",
                numero_pattern="^\\d{6}$",
                seed_version=1,
            )
        )
        db.commit()
        resp = client.get("/api/pcg/plan", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["plan"] == "PCG"
        assert data["version"] == "v1"
        assert data["numero_pattern"] == "^\\d{6}$"

    def test_switch_plan_refuse_si_ecritures_existent(self, client, auth_headers, db, admin_user):
        db.add(models.GlobalSetting(key="plan_comptable", value=models.PlanComptable.PCG.value))
        db.add(
            models.ChartRegistry(
                code=models.PlanComptable.PCG.value,
                libelle="PCG",
                version="v1",
                locale="fr-FR",
                numero_pattern="^\\d{6}$",
                seed_version=1,
            )
        )
        db.add(
            models.ChartRegistry(
                code=models.PlanComptable.SYSCOHADA.value,
                libelle="SYSCOHADA",
                version="v1",
                locale="fr-OHADA",
                numero_pattern="^\\d{1,4}$",
                seed_version=1,
            )
        )
        classe = models.ClasseComptable(numero=6, libelle="Charges", chart_of_accounts=models.PlanComptable.PCG.value)
        journal = models.Journal(code="OD2", libelle="OD", type=models.TypeJournal.OPERATIONS_DIVERSES)
        db.add_all([classe, journal])
        db.flush()
        compte = models.CompteGeneral(
            numero="607000",
            libelle="Achats",
            type=models.TypeCompteGeneral.CHARGE,
            classe_id=classe.id,
            chart_of_accounts=models.PlanComptable.PCG.value,
        )
        compte2 = models.CompteGeneral(
            numero="512000",
            libelle="Banque",
            type=models.TypeCompteGeneral.ACTIF,
            classe_id=classe.id,
            chart_of_accounts=models.PlanComptable.PCG.value,
        )
        db.add_all([compte, compte2])
        db.flush()
        ecriture = models.EcritureGrandLivre(
            reference="GL-OD2-1",
            date_ecriture=models._now(),
            libelle="Test",
            journal_id=journal.id,
            user_id=admin_user.id,
        )
        db.add(ecriture)
        db.flush()
        db.add(models.LigneEcriture(ecriture_id=ecriture.id, compte_id=compte.id, debit=100, credit=0))
        db.add(models.LigneEcriture(ecriture_id=ecriture.id, compte_id=compte2.id, debit=0, credit=100))
        db.commit()

        resp = client.put("/api/pcg/plan", headers=auth_headers, json={"plan": "SYSCOHADA"})
        assert resp.status_code == 409

    def test_list_classes(self, client, auth_headers, sample_classe):
        resp = client.get("/api/pcg/classes", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_list_comptes_generaux(self, client, auth_headers, sample_compte_general):
        resp = client.get("/api/pcg/comptes", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_create_compte_general(self, client, auth_headers, sample_classe):
        resp = client.post("/api/pcg/comptes", headers=auth_headers, json={
            "numero": "641001",
            "libelle": "Salaires bruts",
            "type": "CHARGE",
            "classe_id": sample_classe.id,
        })
        assert resp.status_code == 201
        assert resp.json()["data"]["numero"] == "641001"

    def test_create_compte_general_duplicate(self, client, auth_headers, sample_compte_general, sample_classe):
        resp = client.post("/api/pcg/comptes", headers=auth_headers, json={
            "numero": sample_compte_general.numero,
            "libelle": "Doublon",
            "type": "CHARGE",
            "classe_id": sample_classe.id,
        })
        assert resp.status_code == 400

    def test_list_taux_tva(self, client, auth_headers, db):
        from models import TauxTVA
        db.add(TauxTVA(taux=20.0, libelle="TVA 20%"))
        db.commit()
        resp = client.get("/api/pcg/tva", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_filter_comptes_by_classe(self, client, auth_headers, sample_compte_general, sample_classe):
        resp = client.get(f"/api/pcg/comptes?classe_id={sample_classe.id}", headers=auth_headers)
        assert resp.status_code == 200
        for c in resp.json()["data"]:
            assert c["classe_id"] == sample_classe.id

    def test_search_comptes(self, client, auth_headers, sample_compte_general):
        resp = client.get(f"/api/pcg/comptes?search={sample_compte_general.numero[:3]}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 1

    def test_get_plan_config(self, client, auth_headers, db):
        registry = models.ChartRegistry(
            code=models.PlanComptable.PCG.value,
            libelle="PCG",
            version="v1",
            locale="fr-FR",
            numero_pattern="^\\d{6}$",
            seed_version=1,
        )
        classe = models.ClasseComptable(numero=4, libelle="Tiers", chart_of_accounts=models.PlanComptable.PCG.value)
        db.add_all([registry, classe])
        db.flush()
        compte = models.CompteGeneral(
            numero="411000",
            libelle="Clients",
            type=models.TypeCompteGeneral.ACTIF,
            classe_id=classe.id,
            chart_of_accounts=models.PlanComptable.PCG.value,
            system_role=models.SystemAccountRole.CLIENT,
            is_collectif=True,
        )
        db.add(compte)
        db.flush()
        db.add(
            models.PlanCompteConfig(
                chart_registry_id=registry.id,
                role=models.PlanCompteRole.CLIENT_COLLECTIF,
                compte_general_id=compte.id,
            )
        )
        db.commit()

        resp = client.get("/api/pcg/config?plan=PCG", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["plan"] == "PCG"
        assert len(resp.json()["data"]["items"]) == 1
