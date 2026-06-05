"""Tests révisions budgétaires — TICKET-004."""
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import models
from database import get_db
from main import app


@pytest.fixture()
def api_client(db, monkeypatch):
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
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


@pytest.fixture()
def locked_budget(db, admin_user, sample_compte_general):
    budget = models.Budget(
        libelle="Budget test 2026",
        exercice=2026,
        type="ANNUEL",
        is_locked=True,
        user_id=admin_user.id,
    )
    db.add(budget)
    db.flush()

    ligne = models.LigneBudget(
        budget_id=budget.id,
        compte_id=sample_compte_general.id,
        montant_prevu=Decimal("10000.00"),
    )
    db.add(ligne)
    db.commit()
    db.refresh(budget)
    db.refresh(ligne)
    return budget, ligne


class TestRevisionBudget:
    def test_brouillon_non_applique(self, api_client, auth_headers, locked_budget, db):
        budget, ligne = locked_budget
        assert Decimal(str(ligne.montant_prevu)) == Decimal("10000.00")

        resp = api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Avenant Q2",
                "commentaire": "Réduction achats",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "8500.00",
                        "action": "MODIFICATION",
                    }
                ],
            },
        )
        assert resp.status_code == 201
        revision = resp.json()["data"]
        assert revision["statut"] == "BROUILLON"
        assert revision["numero"] == f"REV-{budget.id}-001"

        detail = api_client.get(f"/api/revisions/{revision['id']}", headers=auth_headers)
        assert detail.status_code == 200

        refreshed = db.query(models.LigneBudget).filter(models.LigneBudget.id == ligne.id).first()
        assert Decimal(str(refreshed.montant_prevu)) == Decimal("10000.00")

    def test_validation_modification_met_a_jour_ligne(self, api_client, auth_headers, locked_budget, db):
        budget, ligne = locked_budget

        create = api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Avenant validation",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "7500.00",
                        "action": "MODIFICATION",
                    }
                ],
            },
        )
        assert create.status_code == 201
        revision_id = create.json()["data"]["id"]

        valider = api_client.patch(f"/api/revisions/{revision_id}/valider", headers=auth_headers)
        assert valider.status_code == 200
        assert valider.json()["data"]["statut"] == "VALIDEE"
        assert valider.json()["data"]["validated_at"] is not None

        refreshed = db.query(models.LigneBudget).filter(models.LigneBudget.id == ligne.id).first()
        assert Decimal(str(refreshed.montant_prevu)) == Decimal("7500.00")

    def test_annulation_revision_brouillon(self, api_client, auth_headers, locked_budget, db):
        budget, ligne = locked_budget

        create = api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Avenant annulé",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "5000.00",
                        "action": "MODIFICATION",
                    }
                ],
            },
        )
        revision_id = create.json()["data"]["id"]

        annuler = api_client.patch(f"/api/revisions/{revision_id}/annuler", headers=auth_headers)
        assert annuler.status_code == 200
        assert annuler.json()["data"]["statut"] == "ANNULEE"

        refreshed = db.query(models.LigneBudget).filter(models.LigneBudget.id == ligne.id).first()
        assert Decimal(str(refreshed.montant_prevu)) == Decimal("10000.00")

    def test_suppression_met_montant_a_zero(self, api_client, auth_headers, locked_budget, db):
        budget, ligne = locked_budget

        create = api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Suppression ligne",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "0",
                        "action": "SUPPRESSION",
                    }
                ],
            },
        )
        assert create.status_code == 201
        revision_id = create.json()["data"]["id"]
        assert create.json()["data"]["lignes"][0]["montant_apres"] == "0.00"

        valider = api_client.patch(f"/api/revisions/{revision_id}/valider", headers=auth_headers)
        assert valider.status_code == 200

        refreshed = db.query(models.LigneBudget).filter(models.LigneBudget.id == ligne.id).first()
        assert refreshed is not None
        assert Decimal(str(refreshed.montant_prevu)) == Decimal("0")

    def test_budget_non_verrouille_refuse_revision(self, api_client, auth_headers, db, admin_user, sample_compte_general):
        budget = models.Budget(
            libelle="Budget ouvert",
            exercice=2026,
            type="ANNUEL",
            is_locked=False,
            user_id=admin_user.id,
        )
        db.add(budget)
        db.flush()
        ligne = models.LigneBudget(
            budget_id=budget.id,
            compte_id=sample_compte_general.id,
            montant_prevu=Decimal("1000.00"),
        )
        db.add(ligne)
        db.commit()

        resp = api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Tentative",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "900.00",
                        "action": "MODIFICATION",
                    }
                ],
            },
        )
        assert resp.status_code == 400
        assert "verrouillé" in resp.json()["message"].lower()

    def test_liste_revisions_paginee(self, api_client, auth_headers, locked_budget):
        budget, ligne = locked_budget

        api_client.post(
            f"/api/budgets/{budget.id}/revisions",
            headers=auth_headers,
            json={
                "libelle": "Rev 1",
                "lignes": [
                    {
                        "ligne_budget_id": ligne.id,
                        "compte_id": ligne.compte_id,
                        "montant_apres": "9000.00",
                        "action": "MODIFICATION",
                    }
                ],
            },
        )

        liste = api_client.get(f"/api/budgets/{budget.id}/revisions", headers=auth_headers)
        assert liste.status_code == 200
        body = liste.json()
        assert body["meta"]["total"] == 1
        assert len(body["data"]) == 1
        assert body["data"][0]["numero"] == f"REV-{budget.id}-001"
