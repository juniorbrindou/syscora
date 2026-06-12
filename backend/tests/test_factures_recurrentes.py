"""Tests Epic 7 — factures récurrentes : échéances, génération, idempotence (TICKET-161/162)."""
from datetime import datetime, timedelta, timezone

import pytest

import models
import recurrence_service


@pytest.fixture()
def sample_tva(db):
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20%")
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return tva


@pytest.fixture()
def modele_du(db, sample_tiers, sample_tva, admin_user):
    """Modèle mensuel dont l'échéance est dépassée (génération due)."""
    modele = models.FactureRecurrente(
        libelle="Maintenance mensuelle",
        tiers_id=sample_tiers.id,
        periodicite=models.PeriodiciteRecurrence.MENSUELLE,
        jour_emission=1,
        date_debut=datetime(2026, 1, 1),
        prochaine_emission=datetime(2026, 6, 1),  # dans le passé
        echeance_jours=30,
        user_id=admin_user.id,
    )
    db.add(modele)
    db.flush()
    db.add(models.LigneFactureRecurrente(
        facture_recurrente_id=modele.id,
        designation="Forfait maintenance",
        quantite=1,
        prix_unitaire_ht="390.0000",
        taux_tva_id=sample_tva.id,
    ))
    db.commit()
    db.refresh(modele)
    return modele


class TestCalculEcheances:
    def test_premiere_emission_jour_avant(self):
        d = datetime(2026, 6, 15, tzinfo=timezone.utc)
        result = recurrence_service.premiere_emission(d, 20, models.PeriodiciteRecurrence.MENSUELLE)
        assert result.date().isoformat() == "2026-06-20"

    def test_premiere_emission_jour_passe(self):
        d = datetime(2026, 6, 15, tzinfo=timezone.utc)
        result = recurrence_service.premiere_emission(d, 1, models.PeriodiciteRecurrence.MENSUELLE)
        assert result.date().isoformat() == "2026-07-01"

    def test_emission_suivante_trimestrielle(self):
        d = datetime(2026, 6, 20, tzinfo=timezone.utc)
        result = recurrence_service.emission_suivante(d, 20, models.PeriodiciteRecurrence.TRIMESTRIELLE)
        assert result.date().isoformat() == "2026-09-20"

    def test_emission_suivante_annuelle(self):
        d = datetime(2026, 6, 20, tzinfo=timezone.utc)
        result = recurrence_service.emission_suivante(d, 20, models.PeriodiciteRecurrence.ANNUELLE)
        assert result.date().isoformat() == "2027-06-20"

    def test_emission_suivante_semestrielle(self):
        d = datetime(2026, 10, 5, tzinfo=timezone.utc)
        result = recurrence_service.emission_suivante(d, 5, models.PeriodiciteRecurrence.SEMESTRIELLE)
        assert result.date().isoformat() == "2027-04-05"


class TestApiRecurrentes:
    def test_create_jour_invalide(self, client, auth_headers, sample_tiers, sample_tva):
        resp = client.post("/api/factures-recurrentes", headers=auth_headers, json={
            "libelle": "Test",
            "tiers_id": sample_tiers.id,
            "periodicite": "MENSUELLE",
            "jour_emission": 31,
            "date_debut": "2026-06-01T00:00:00",
            "lignes": [{"designation": "X", "quantite": 1, "prix_unitaire_ht": 10, "taux_tva_id": sample_tva.id}],
        })
        assert resp.status_code == 422

    def test_create_calcule_prochaine_emission(self, client, auth_headers, sample_tiers, sample_tva):
        resp = client.post("/api/factures-recurrentes", headers=auth_headers, json={
            "libelle": "Abonnement",
            "tiers_id": sample_tiers.id,
            "periodicite": "MENSUELLE",
            "jour_emission": 15,
            "date_debut": "2026-06-01T00:00:00",
            "lignes": [{"designation": "X", "quantite": 1, "prix_unitaire_ht": 10, "taux_tva_id": sample_tva.id}],
        })
        assert resp.status_code == 201, resp.text
        assert resp.json()["data"]["prochaine_emission"].startswith("2026-06-15")

    def test_date_fin_anterieure_refusee(self, client, auth_headers, sample_tiers, sample_tva):
        resp = client.post("/api/factures-recurrentes", headers=auth_headers, json={
            "libelle": "Test",
            "tiers_id": sample_tiers.id,
            "periodicite": "MENSUELLE",
            "jour_emission": 1,
            "date_debut": "2026-06-01T00:00:00",
            "date_fin": "2026-05-01T00:00:00",
            "lignes": [{"designation": "X", "quantite": 1, "prix_unitaire_ht": 10, "taux_tva_id": sample_tva.id}],
        })
        assert resp.status_code == 422

    def test_toggle_pause(self, client, auth_headers, modele_du):
        resp = client.post(f"/api/factures-recurrentes/{modele_du.id}/toggle", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["is_active"] is False

    def test_generer_manuellement(self, client, auth_headers, db, modele_du):
        resp = client.post(f"/api/factures-recurrentes/{modele_du.id}/generer", headers=auth_headers)
        assert resp.status_code == 200, resp.text
        facture_info = resp.json()["data"]
        assert facture_info["statut"] == "BROUILLON"

        facture = db.query(models.Facture).filter(models.Facture.id == facture_info["id"]).first()
        assert facture.facture_recurrente_id == modele_du.id
        assert float(facture.total_ttc) == 468.0  # 390 + 20% TVA

    def test_generer_modele_en_pause_refuse(self, client, auth_headers, db, modele_du):
        modele_du.is_active = False
        db.commit()
        resp = client.post(f"/api/factures-recurrentes/{modele_du.id}/generer", headers=auth_headers)
        assert resp.status_code == 422


class TestGenerationBatch:
    def test_generation_due(self, db, modele_du):
        factures = recurrence_service.generer_factures_dues(db)
        assert len(factures) == 1
        db.refresh(modele_du)
        assert modele_du.nb_factures_generees == 1

    def test_idempotence_meme_jour(self, db, modele_du):
        recurrence_service.generer_factures_dues(db)
        factures = recurrence_service.generer_factures_dues(db)
        assert factures == []  # prochaine_emission avancée — pas de doublon

    def test_rattrapage_sans_rafale(self, db, modele_du):
        # 6 mois de retard → une seule facture, échéance recalée dans le futur
        modele_du.prochaine_emission = datetime(2026, 1, 1)
        db.commit()

        factures = recurrence_service.generer_factures_dues(db)
        assert len(factures) == 1
        db.refresh(modele_du)
        prochaine = modele_du.prochaine_emission
        if prochaine.tzinfo is None:
            prochaine = prochaine.replace(tzinfo=timezone.utc)
        assert prochaine > datetime.now(timezone.utc)

    def test_date_fin_atteinte_desactive(self, db, modele_du):
        modele_du.date_fin = datetime(2026, 5, 1)  # avant la prochaine émission
        db.commit()

        factures = recurrence_service.generer_factures_dues(db)
        assert factures == []
        db.refresh(modele_du)
        assert modele_du.is_active is False

    def test_modele_inactif_ignore(self, db, modele_du):
        modele_du.is_active = False
        db.commit()
        factures = recurrence_service.generer_factures_dues(db)
        assert factures == []
