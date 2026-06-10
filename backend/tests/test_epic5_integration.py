"""Tests TICKET-136 — intégration Epic 5 : clôture, rapports, exports, avoirs, relances."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

import models
import relance_service
from email_service import EmailSendError
from gl_validation import assert_ecriture_equilibree

UTC = timezone.utc


# ── Fixtures plan comptable & exercice 2025 ───────────────────────────────────

@pytest.fixture()
def plan_minimal(db):
    classes = {}
    for numero, libelle in [(1, "Capitaux"), (4, "Tiers"), (6, "Charges"), (7, "Produits")]:
        c = models.ClasseComptable(numero=numero, libelle=libelle)
        db.add(c)
        db.flush()
        classes[numero] = c

    comptes = {}
    for numero, libelle, typ, classe in [
        ("120000", "Résultat de l'exercice (bénéfice)", models.TypeCompteGeneral.PASSIF, 1),
        ("411000", "Clients", models.TypeCompteGeneral.ACTIF, 4),
        ("445700", "TVA collectée", models.TypeCompteGeneral.PASSIF, 4),
        ("601000", "Achats", models.TypeCompteGeneral.CHARGE, 6),
        ("706000", "Prestations de services", models.TypeCompteGeneral.PRODUIT, 7),
    ]:
        cg = models.CompteGeneral(numero=numero, libelle=libelle, type=typ, classe_id=classes[classe].id)
        db.add(cg)
        db.flush()
        comptes[numero] = cg
    db.commit()
    return comptes


@pytest.fixture()
def journal_vte(db):
    j = models.Journal(code="VTE", libelle="Journal des Ventes", type=models.TypeJournal.VENTES)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@pytest.fixture()
def periodes_2025_closes(db, admin_user):
    periodes = []
    for m in range(1, 13):
        p = models.PeriodeComptable(
            libelle=f"M{m} 2025",
            exercice=2025,
            mois_debut=m,
            mois_fin=m,
            is_closed=True,
            closed_at=datetime.now(UTC),
            closed_by_id=admin_user.id,
        )
        db.add(p)
        periodes.append(p)
    db.commit()
    return periodes


@pytest.fixture()
def ecritures_gl_2025(db, plan_minimal, journal_vte, admin_user):
    """Vente 1200 TTC (1000 HT + 200 TVA) + achat 400 → résultat net attendu : +600."""
    vente = models.EcritureGrandLivre(
        reference="GL-VTE-TEST-2025-1",
        date_ecriture=datetime(2025, 6, 15, tzinfo=UTC),
        libelle="Vente test 2025",
        journal_id=journal_vte.id,
        user_id=admin_user.id,
    )
    db.add(vente)
    db.flush()
    db.add_all([
        models.LigneEcriture(ecriture_id=vente.id, compte_id=plan_minimal["411000"].id,
                             libelle="Client", debit=Decimal("1200"), credit=Decimal("0")),
        models.LigneEcriture(ecriture_id=vente.id, compte_id=plan_minimal["706000"].id,
                             libelle="Prestation", debit=Decimal("0"), credit=Decimal("1000")),
        models.LigneEcriture(ecriture_id=vente.id, compte_id=plan_minimal["445700"].id,
                             libelle="TVA", debit=Decimal("0"), credit=Decimal("200")),
    ])

    achat = models.EcritureGrandLivre(
        reference="GL-VTE-TEST-2025-2",
        date_ecriture=datetime(2025, 9, 10, tzinfo=UTC),
        libelle="Achat test 2025",
        journal_id=journal_vte.id,
        user_id=admin_user.id,
    )
    db.add(achat)
    db.flush()
    db.add_all([
        models.LigneEcriture(ecriture_id=achat.id, compte_id=plan_minimal["601000"].id,
                             libelle="Achat", debit=Decimal("400"), credit=Decimal("0")),
        models.LigneEcriture(ecriture_id=achat.id, compte_id=plan_minimal["411000"].id,
                             libelle="Contrepartie", debit=Decimal("0"), credit=Decimal("400")),
    ])
    db.commit()
    return vente, achat


@pytest.fixture()
def exercice_2025(api_client, auth_headers):
    resp = api_client.post(
        "/api/exercices/",
        headers=auth_headers,
        json={
            "annee": 2025,
            "date_debut": "2025-01-01T00:00:00Z",
            "date_fin": "2025-12-31T23:59:59Z",
        },
    )
    assert resp.status_code == 201
    return resp.json()["data"]


# ── Cycle clôture complet ─────────────────────────────────────────────────────

class TestCycleClotureComplet:
    def test_preview_puis_cloture(
        self, api_client, auth_headers, exercice_2025, periodes_2025_closes, ecritures_gl_2025, db
    ):
        preview = api_client.get(
            f"/api/exercices/{exercice_2025['id']}/preview-cloture", headers=auth_headers,
        )
        assert preview.status_code == 200
        p = preview.json()["data"]
        assert float(p["total_charges"]) == 400.0
        assert float(p["total_produits"]) == 1000.0
        assert float(p["resultat_net"]) == 600.0
        assert p["warnings"] == []

        cloture = api_client.post(
            f"/api/exercices/{exercice_2025['id']}/cloture", headers=auth_headers,
        )
        assert cloture.status_code == 200
        data = cloture.json()["data"]
        assert data["statut"] == "CLOS"
        assert float(data["resultat_net"]) == 600.0
        assert data["ecritures_resultat_generees"] is True

    def test_ecritures_cloture_et_an_generees(
        self, api_client, auth_headers, exercice_2025, periodes_2025_closes, ecritures_gl_2025, db
    ):
        api_client.post(f"/api/exercices/{exercice_2025['id']}/cloture", headers=auth_headers)

        journal_cloture = db.query(models.Journal).filter(models.Journal.code == "CLOTURE").first()
        journal_an = db.query(models.Journal).filter(models.Journal.code == "AN").first()
        assert journal_cloture is not None
        assert journal_an is not None

        ecriture_resultat = (
            db.query(models.EcritureGrandLivre)
            .filter(models.EcritureGrandLivre.reference == "CLOT-2025-RESULTAT")
            .first()
        )
        assert ecriture_resultat is not None
        assert ecriture_resultat.journal_id == journal_cloture.id
        assert ecriture_resultat.is_locked is True
        assert_ecriture_equilibree(ecriture_resultat.lignes)

        ecriture_an = (
            db.query(models.EcritureGrandLivre)
            .filter(models.EcritureGrandLivre.reference == "AN-2026-001")
            .first()
        )
        assert ecriture_an is not None
        assert ecriture_an.journal_id == journal_an.id

    def test_ecriture_sur_periode_close_refusee(
        self, api_client, auth_headers, exercice_2025, periodes_2025_closes, ecritures_gl_2025,
        plan_minimal, journal_vte
    ):
        api_client.post(f"/api/exercices/{exercice_2025['id']}/cloture", headers=auth_headers)

        resp = api_client.post(
            "/api/grand-livre",
            headers=auth_headers,
            json={
                "date_ecriture": "2025-07-15T10:00:00Z",
                "libelle": "Tentative écriture sur exercice clos",
                "journal_id": journal_vte.id,
                "lignes": [
                    {"compte_id": plan_minimal["411000"].id, "debit": "100", "credit": "0"},
                    {"compte_id": plan_minimal["706000"].id, "debit": "0", "credit": "100"},
                ],
            },
        )
        assert resp.status_code == 400

    def test_double_cloture_refusee(
        self, api_client, auth_headers, exercice_2025, periodes_2025_closes, ecritures_gl_2025
    ):
        api_client.post(f"/api/exercices/{exercice_2025['id']}/cloture", headers=auth_headers)
        resp = api_client.post(f"/api/exercices/{exercice_2025['id']}/cloture", headers=auth_headers)
        assert resp.status_code == 409


# ── Rapports analytiques cohérents ────────────────────────────────────────────

@pytest.fixture()
def ecritures_analytiques(db, admin_user):
    charge = models.CompteAnalytique(code="601000", libelle="Achats", type=models.TypeCompte.CHARGE)
    produit = models.CompteAnalytique(code="706000", libelle="Prestations", type=models.TypeCompte.PRODUIT)
    axe = models.AxeAnalytique(code="CC-IT", libelle="IT", type=models.TypeAxe.CENTRE_COUT)
    db.add_all([charge, produit, axe])
    db.flush()

    for i, (compte, sens, montant) in enumerate([
        (charge, models.SensEcriture.DEBIT, Decimal("400")),
        (produit, models.SensEcriture.CREDIT, Decimal("400")),
        (produit, models.SensEcriture.CREDIT, Decimal("600")),
    ], start=1):
        db.add(models.EcritureAnalytique(
            reference=f"ECR-20250615-{i:05d}",
            date_ecriture=datetime(2025, 6, 15, tzinfo=UTC),
            libelle=f"Écriture test {i}",
            montant=montant,
            sens=sens,
            devise="EUR",
            compte_id=compte.id,
            axe_id=axe.id,
            user_id=admin_user.id,
        ))
    db.commit()
    return charge, produit, axe


PERIODE_2025 = "date_debut=2025-01-01T00:00:00Z&date_fin=2025-12-31T23:59:59Z"


class TestRapportsCoherents:
    def test_pnl_coherent(self, api_client, auth_headers, ecritures_analytiques):
        resp = api_client.get(f"/api/rapports/analytique/pnl?{PERIODE_2025}", headers=auth_headers)
        assert resp.status_code == 200
        totaux = resp.json()["data"]["totaux"]
        charges = float(totaux["total_charges"])
        produits = float(totaux["total_produits"])
        resultat = float(totaux["resultat_net"])
        assert charges == 400.0
        assert produits == 1000.0
        assert charges + resultat == pytest.approx(produits)

    def test_balance_equilibre(self, api_client, auth_headers, ecritures_analytiques, db, admin_user):
        # Ajoute un crédit de 600 sur le compte charge pour équilibrer débits/crédits
        charge, _, axe = ecritures_analytiques
        db.add(models.EcritureAnalytique(
            reference="ECR-20250616-00099",
            date_ecriture=datetime(2025, 6, 16, tzinfo=UTC),
            libelle="Contrepartie équilibre",
            montant=Decimal("600"),
            sens=models.SensEcriture.DEBIT,
            devise="EUR",
            compte_id=charge.id,
            axe_id=axe.id,
            user_id=admin_user.id,
        ))
        db.commit()

        resp = api_client.get(f"/api/rapports/analytique/balance?{PERIODE_2025}", headers=auth_headers)
        assert resp.status_code == 200
        totaux = resp.json()["data"]["totaux"]
        assert float(totaux["total_debit"]) == float(totaux["total_credit"])
        assert totaux["equilibre"] is True

    def test_budget_reel_cumul(self, api_client, auth_headers, plan_minimal, journal_vte, ecritures_gl_2025):
        resp = api_client.get("/api/rapports/analytique/budget-reel?annee=2025", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        somme_mensuelle = sum(float(p["realise"]) for p in data["periodes"])
        assert float(data["cumul"]["realise"]) == pytest.approx(somme_mensuelle)


# ── Exports ───────────────────────────────────────────────────────────────────

class TestExports:
    def test_export_pnl_xlsx(self, api_client, auth_headers, ecritures_analytiques):
        resp = api_client.get(
            f"/api/rapports/analytique/pnl/export?{PERIODE_2025}&format=xlsx", headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert len(resp.content) > 0
        assert resp.content[:2] == b"PK"  # signature ZIP des fichiers xlsx

    def test_export_csv_ecritures(self, api_client, auth_headers, ecritures_analytiques):
        resp = api_client.get("/api/ecritures/export?format=csv", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.content.startswith(b"\xef\xbb\xbf")  # BOM UTF-8
        premiere_ligne = resp.content.decode("utf-8-sig").splitlines()[0]
        assert ";" in premiere_ligne


# ── Avoirs (cycle complet via API) ────────────────────────────────────────────

@pytest.fixture()
def facture_emise_2026(api_client, auth_headers, db, plan_minimal, journal_vte, admin_user):
    """Facture créée puis émise via l'API sur une période ouverte (2026)."""
    tva = models.TauxTVA(taux=20.0, libelle="TVA 20 %")
    tiers = models.Tiers(code="CLI-INT", raison_sociale="Client Intégration", type=models.TypeTiers.CLIENT,
                         email="client@example.com")
    db.add_all([tva, tiers])
    db.commit()

    resp = api_client.post(
        "/api/factures",
        headers=auth_headers,
        json={
            "tiers_id": tiers.id,
            "type": "VENTE",
            "date_facture": "2026-03-15T10:00:00Z",
            "lignes": [{
                "designation": "Prestation intégration",
                "quantite": "1",
                "prix_unitaire_ht": "1000",
                "taux_tva_id": tva.id,
            }],
        },
    )
    assert resp.status_code == 201
    facture = resp.json()["data"]
    emise = api_client.patch(f"/api/factures/{facture['id']}/emettre", headers=auth_headers)
    assert emise.status_code == 200
    return emise.json()["data"]


class TestAvoirsIntegration:
    def _payload(self, facture_id, ttc="600", ht="500", tva="100"):
        return {
            "facture_origine_id": facture_id,
            "date_avoir": "2026-03-20T10:00:00Z",
            "motif": "Test intégration",
            "lignes": [{
                "designation": "Remise",
                "quantite": "1",
                "prix_unitaire_ht": ht,
                "montant_ht": ht,
                "montant_tva": tva,
                "montant_ttc": ttc,
            }],
        }

    def test_cycle_avoir_complet(self, api_client, auth_headers, facture_emise_2026, db):
        resp = api_client.post("/api/avoirs", headers=auth_headers, json=self._payload(facture_emise_2026["id"]))
        assert resp.status_code == 201
        avoir = resp.json()["data"]

        emis = api_client.post(f"/api/avoirs/{avoir['id']}/emettre", headers=auth_headers)
        assert emis.status_code == 200
        ecriture_id = emis.json()["data"]["ecriture_gl_id"]
        assert ecriture_id is not None

        ecriture = db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == ecriture_id
        ).first()
        assert_ecriture_equilibree(ecriture.lignes)

        pdf = api_client.get(f"/api/avoirs/{avoir['id']}/pdf", headers=auth_headers)
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"

    def test_depassement_montant_facture_422(self, api_client, auth_headers, facture_emise_2026):
        resp = api_client.post(
            "/api/avoirs", headers=auth_headers,
            json=self._payload(facture_emise_2026["id"], ttc="6000", ht="5000", tva="1000"),
        )
        assert resp.status_code == 422


# ── Relances ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def facture_retard(db, admin_user):
    tiers = models.Tiers(code="CLI-RET", raison_sociale="Client Retard", type=models.TypeTiers.CLIENT,
                         email="retard@example.com")
    db.add(tiers)
    db.flush()
    facture = models.Facture(
        numero="VT-RETARD-001",
        type="VENTE",
        statut="EMISE",
        tiers_id=tiers.id,
        date_facture=datetime.now(UTC) - timedelta(days=45),
        date_echeance=datetime.now(UTC) - timedelta(days=15),
        total_ht=Decimal("1000"),
        total_tva=Decimal("200"),
        total_ttc=Decimal("1200"),
        user_id=admin_user.id,
    )
    db.add(facture)
    db.commit()
    db.refresh(facture)
    return facture


class TestRelancesIntegration:
    def test_jours_retard_calcules(self, api_client, auth_headers, facture_retard):
        resp = api_client.get("/api/relances/factures-en-retard", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) == 1
        assert 14 <= data[0]["jours_retard"] <= 16

    def test_envoi_ok_statut_envoyee(self, api_client, auth_headers, facture_retard, monkeypatch):
        monkeypatch.setattr(relance_service, "send_email", lambda *a, **k: None)
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_retard.id, "niveau": 1},
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["statut"] == "ENVOYEE"

    def test_echec_smtp_statut_echec(self, api_client, auth_headers, facture_retard, monkeypatch):
        def boom(*a, **k):
            raise EmailSendError("SMTP down")
        monkeypatch.setattr(relance_service, "send_email", boom)
        resp = api_client.post(
            "/api/relances", headers=auth_headers,
            json={"facture_id": facture_retard.id, "niveau": 1},
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["statut"] == "ECHEC"

    def test_historique_tiers_trie_desc(self, api_client, auth_headers, facture_retard, monkeypatch, db):
        monkeypatch.setattr(relance_service, "send_email", lambda *a, **k: None)
        for niveau in (1, 2):
            api_client.post(
                "/api/relances", headers=auth_headers,
                json={"facture_id": facture_retard.id, "niveau": niveau},
            )
        resp = api_client.get(f"/api/relances/tiers/{facture_retard.tiers_id}", headers=auth_headers)
        assert resp.status_code == 200
        dates = [r["date_relance"] for r in resp.json()["data"]]
        assert dates == sorted(dates, reverse=True)


# ── Seed démo Epic 5 ──────────────────────────────────────────────────────────

class TestSeedDemoEpic5:
    def test_seed_demo_epic5_idempotent(self, db, admin_user):
        from seeders.orchestrator import _seed_demo_data, _seed_demo_epic5

        _seed_demo_data(db, admin_user.id)
        _seed_demo_epic5(db, admin_user.id)
        db.commit()

        exercice = db.query(models.ExerciceComptable).filter_by(annee=2025).first()
        assert exercice is not None
        assert exercice.statut == models.ExerciceStatut.OUVERT

        periodes = db.query(models.PeriodeComptable).filter_by(exercice=2025).all()
        assert len(periodes) == 12
        assert all(p.is_closed for p in periodes)

        facture = db.query(models.Facture).filter_by(numero="VT-DEMO-EPIC5-001").first()
        assert facture is not None
        assert facture.statut == "EMISE"

        avoir = db.query(models.Avoir).filter_by(numero_avoir="AV-DEMO-EPIC5-001").first()
        assert avoir is not None
        assert avoir.statut == models.AvoirStatut.BROUILLON

        # Idempotence : un second appel ne duplique rien
        _seed_demo_epic5(db, admin_user.id)
        db.commit()
        assert db.query(models.ExerciceComptable).filter_by(annee=2025).count() == 1
        assert db.query(models.PeriodeComptable).filter_by(exercice=2025).count() == 12
