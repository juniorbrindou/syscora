"""Tests API règles répartition (TICKET-105 / 107 / 113)."""
from datetime import datetime, timezone

import models


def _create_regle_payload(axe_a_id: int, axe_b_id: int) -> dict:
    return {
        "libelle": "API Test 70-30",
        "type_cle": "FIXE",
        "compte_prefix": "6",
        "is_active": True,
        "lignes": [
            {"axe_id": axe_a_id, "pourcentage": 70},
            {"axe_id": axe_b_id, "pourcentage": 30},
        ],
    }


def test_crud_regle(client, db, auth_headers, admin_user):
    axe_a = models.AxeAnalytique(code="AX-1", libelle="A", type=models.TypeAxe.CENTRE_COUT)
    axe_b = models.AxeAnalytique(code="AX-2", libelle="B", type=models.TypeAxe.CENTRE_COUT)
    db.add_all([axe_a, axe_b])
    db.commit()
    db.refresh(axe_a)
    db.refresh(axe_b)

    resp = client.post(
        "/api/regles-repartition",
        json=_create_regle_payload(axe_a.id, axe_b.id),
        headers=auth_headers,
    )
    assert resp.status_code == 201
    regle_id = resp.json()["data"]["id"]

    resp = client.get(f"/api/regles-repartition/{regle_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["libelle"] == "API Test 70-30"

    resp = client.get("/api/regles-repartition", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] >= 1


def test_simuler_et_executer(client, db, auth_headers, admin_user):
    axe_a = models.AxeAnalytique(code="AX-S1", libelle="A", type=models.TypeAxe.CENTRE_COUT)
    axe_b = models.AxeAnalytique(code="AX-S2", libelle="B", type=models.TypeAxe.CENTRE_COUT)
    compte = models.CompteAnalytique(code="601000", libelle="Achats", type=models.TypeCompte.CHARGE)
    db.add_all([axe_a, axe_b, compte])
    db.flush()
    ecriture = models.EcritureAnalytique(
        reference="ECR-API-001",
        date_ecriture=datetime(2026, 4, 1, tzinfo=timezone.utc),
        libelle="Charge API",
        montant=500.0,
        sens=models.SensEcriture.DEBIT,
        devise="EUR",
        compte_id=compte.id,
        axe_id=axe_a.id,
        user_id=admin_user.id,
    )
    db.add(ecriture)
    db.commit()
    db.refresh(axe_a)
    db.refresh(axe_b)

    resp = client.post(
        "/api/regles-repartition",
        json=_create_regle_payload(axe_a.id, axe_b.id),
        headers=auth_headers,
    )
    regle_id = resp.json()["data"]["id"]

    resp = client.post(f"/api/regles-repartition/{regle_id}/simuler", json={}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["nb_traitees"] == 1
    assert db.query(models.RepartitionAnalytique).count() == 0

    resp = client.post(f"/api/regles-repartition/{regle_id}/executer", json={}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["nb_traitees"] == 1
    assert db.query(models.RepartitionAnalytique).count() == 1

    resp = client.get(f"/api/regles-repartition/{regle_id}/executions", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 1


def test_duplicate_regle(client, db, auth_headers):
    axe = models.AxeAnalytique(code="AX-D", libelle="D", type=models.TypeAxe.CENTRE_COUT)
    db.add(axe)
    db.commit()
    db.refresh(axe)
    payload = {
        "libelle": "Original",
        "type_cle": "FIXE",
        "lignes": [{"axe_id": axe.id, "pourcentage": 100}],
    }
    resp = client.post("/api/regles-repartition", json=payload, headers=auth_headers)
    regle_id = resp.json()["data"]["id"]
    resp = client.post(f"/api/regles-repartition/{regle_id}/duplicate", headers=auth_headers)
    assert resp.status_code == 200
    assert "copie" in resp.json()["data"]["libelle"].lower()
    assert resp.json()["data"]["is_active"] is False
