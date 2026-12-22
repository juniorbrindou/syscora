"""Tests rapprochement bancaire automatique (TICKET-006)."""
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from matching_service import score_match
import models


@pytest.fixture()
def classe_financiere(db):
    classe = models.ClasseComptable(numero=5, libelle="Comptes financiers")
    db.add(classe)
    db.commit()
    db.refresh(classe)
    return classe


@pytest.fixture()
def compte_gl_banque(db, classe_financiere):
    cg = models.CompteGeneral(
        numero="512100",
        libelle="Banque test rapprochement",
        type=models.TypeCompteGeneral.ACTIF,
        classe_id=classe_financiere.id,
    )
    db.add(cg)
    db.commit()
    db.refresh(cg)
    return cg


@pytest.fixture()
def compte_gl_charge(db, sample_classe):
    cg = models.CompteGeneral(
        numero="607100",
        libelle="Charge test",
        type=models.TypeCompteGeneral.CHARGE,
        classe_id=sample_classe.id,
    )
    db.add(cg)
    db.commit()
    db.refresh(cg)
    return cg


@pytest.fixture()
def journal_bnq(db):
    journal = models.Journal(
        code="BNQ",
        libelle="Banque",
        type=models.TypeJournal.BANQUE,
    )
    db.add(journal)
    db.commit()
    db.refresh(journal)
    return journal


@pytest.fixture()
def compte_bancaire(db, compte_gl_banque):
    cb = models.CompteBancaire(
        code="BNQ-RAPP",
        libelle="Compte rapprochement test",
        compte_gl_id=compte_gl_banque.id,
    )
    db.add(cb)
    db.commit()
    db.refresh(cb)
    return cb


def _creer_ecriture(db, journal, user, compte_gl_banque, compte_gl_charge, *, ref, date_str, libelle, montant, sens_banque):
    """sens_banque CREDIT = encaissement (débit 512), DEBIT = décaissement (crédit 512)."""
    ecriture = models.EcritureGrandLivre(
        reference=ref,
        date_ecriture=datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc),
        libelle=libelle,
        journal_id=journal.id,
        user_id=user.id,
    )
    db.add(ecriture)
    db.flush()

    if sens_banque == "CREDIT":
        lg_banque = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_banque.id,
            libelle=libelle,
            debit=montant,
            credit=Decimal("0"),
        )
        lg_charge = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_charge.id,
            debit=Decimal("0"),
            credit=montant,
        )
    else:
        lg_banque = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_banque.id,
            libelle=libelle,
            debit=Decimal("0"),
            credit=montant,
        )
        lg_charge = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_charge.id,
            debit=montant,
            credit=Decimal("0"),
        )
    db.add(lg_banque)
    db.add(lg_charge)
    db.flush()
    return ecriture, lg_banque


def _creer_transaction(db, compte_bancaire, *, date_str, libelle, montant, sens, ref=None):
    tx = models.TransactionBancaire(
        compte_bancaire_id=compte_bancaire.id,
        date_operation=date_str,
        libelle=libelle,
        montant=montant,
        sens=sens,
        reference_banque=ref,
    )
    db.add(tx)
    db.flush()
    return tx


@pytest.fixture()
def jeu_rapprochement(db, compte_bancaire, compte_gl_banque, compte_gl_charge, journal_bnq, admin_user):
    """5 transactions, 5 lignes GL — 3 matchs évidents (score 100), 2 non matchables."""
    data = {}

    # Match 1 — encaissement client ACME
    _, lg1 = _creer_ecriture(
        db, journal_bnq, admin_user, compte_gl_banque, compte_gl_charge,
        ref="GL-RAPP-001", date_str="2026-01-10", libelle="Virement client ACME",
        montant=Decimal("1500.00"), sens_banque="CREDIT",
    )
    tx1 = _creer_transaction(
        db, compte_bancaire, date_str="2026-01-10", libelle="Virement client ACME",
        montant=Decimal("1500.00"), sens="CREDIT", ref="TX-001",
    )

    # Match 2 — paiement fournisseur BETA
    _, lg2 = _creer_ecriture(
        db, journal_bnq, admin_user, compte_gl_banque, compte_gl_charge,
        ref="GL-RAPP-002", date_str="2026-01-12", libelle="Paiement fournisseur BETA",
        montant=Decimal("800.00"), sens_banque="DEBIT",
    )
    tx2 = _creer_transaction(
        db, compte_bancaire, date_str="2026-01-12", libelle="Paiement fournisseur BETA",
        montant=Decimal("800.00"), sens="DEBIT", ref="TX-002",
    )

    # Match 3 — frais bancaires
    _, lg3 = _creer_ecriture(
        db, journal_bnq, admin_user, compte_gl_banque, compte_gl_charge,
        ref="GL-RAPP-003", date_str="2026-01-15", libelle="Frais bancaires janvier",
        montant=Decimal("25.00"), sens_banque="DEBIT",
    )
    tx3 = _creer_transaction(
        db, compte_bancaire, date_str="2026-01-15", libelle="Frais bancaires janvier",
        montant=Decimal("25.00"), sens="DEBIT", ref="TX-003",
    )

    # Non-match — montant différent
    _, lg4 = _creer_ecriture(
        db, journal_bnq, admin_user, compte_gl_banque, compte_gl_charge,
        ref="GL-RAPP-004", date_str="2026-01-20", libelle="Achat matériel GAMMA",
        montant=Decimal("300.00"), sens_banque="DEBIT",
    )
    tx4 = _creer_transaction(
        db, compte_bancaire, date_str="2026-01-20", libelle="Achat matériel GAMMA",
        montant=Decimal("350.00"), sens="DEBIT", ref="TX-004",
    )

    # Non-match — date trop éloignée
    _, lg5 = _creer_ecriture(
        db, journal_bnq, admin_user, compte_gl_banque, compte_gl_charge,
        ref="GL-RAPP-005", date_str="2026-02-01", libelle="Salaire employé",
        montant=Decimal("2000.00"), sens_banque="DEBIT",
    )
    tx5 = _creer_transaction(
        db, compte_bancaire, date_str="2026-01-05", libelle="Salaire employé",
        montant=Decimal("2000.00"), sens="DEBIT", ref="TX-005",
    )

    db.commit()
    data.update({
        "tx1": tx1, "tx2": tx2, "tx3": tx3, "tx4": tx4, "tx5": tx5,
        "lg1": lg1, "lg2": lg2, "lg3": lg3, "lg4": lg4, "lg5": lg5,
    })
    return data


class TestScoring:
    def test_score_match_parfait(self, db, jeu_rapprochement, journal_bnq, admin_user):
        tx = jeu_rapprochement["tx1"]
        lg = jeu_rapprochement["lg1"]
        ecriture = lg.ecriture or db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == lg.ecriture_id
        ).first()
        score, criteres = score_match(tx, lg, ecriture)
        assert score == 100.0
        assert set(criteres) == {"montant", "sens", "date", "libelle"}

    def test_score_sans_montant(self, db, jeu_rapprochement):
        tx = jeu_rapprochement["tx4"]
        lg = jeu_rapprochement["lg4"]
        ecriture = db.query(models.EcritureGrandLivre).filter(
            models.EcritureGrandLivre.id == lg.ecriture_id
        ).first()
        score, criteres = score_match(tx, lg, ecriture)
        assert "montant" not in criteres
        assert score < 90


class TestSuggestions:
    def test_suggestions_retournent_trois_matchs(
        self, api_client, auth_headers, compte_bancaire, jeu_rapprochement
    ):
        resp = api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/suggestions",
            headers=auth_headers,
            json={},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["suggestions"]) == 3
        scores = [s["score"] for s in data["suggestions"]]
        assert all(s >= 90 for s in scores)
        assert data["unmatched_transactions"] == 2
        assert data["unmatched_lignes"] == 2

    def test_suggestions_refuse_sans_permission_tresorerie_read(
        self, api_client, comptable_headers, comptable_user, compte_bancaire, jeu_rapprochement, db
    ):
        db.add(
            models.UserPermission(
                user_id=comptable_user.id,
                permission="tresorerie.read",
                granted=False,
            )
        )
        db.commit()

        resp = api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/suggestions",
            headers=comptable_headers,
            json={},
        )
        assert resp.status_code == 403

    def test_suggestions_gardent_le_compte_propre_de_la_banque(
        self, api_client, auth_headers, compte_bancaire, jeu_rapprochement, classe_financiere, db
    ):
        compte_cfg = models.CompteGeneral(
            numero="512999",
            libelle="Compte banque configuré sans lignes",
            type=models.TypeCompteGeneral.ACTIF,
            classe_id=classe_financiere.id,
        )
        db.add(compte_cfg)
        db.flush()
        registry = models.ChartRegistry(
            code=models.PlanComptable.PCG.value,
            libelle="PCG",
            version="v1",
            locale="fr-FR",
            numero_pattern="^\\d{6}$",
            seed_version=1,
        )
        db.add(registry)
        db.flush()
        db.add(
            models.PlanCompteConfig(
                chart_registry_id=registry.id,
                role=models.PlanCompteRole.BANQUE,
                compte_general_id=compte_cfg.id,
            )
        )
        db.commit()

        resp = api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/suggestions",
            headers=auth_headers,
            json={},
        )
        assert resp.status_code == 200
        # le compte de la banque appartient au plan actif : le compte configuré ne le remplace pas
        assert len(resp.json()["data"]["suggestions"]) == 3


class TestAutoRapprochement:
    def test_auto_match_score_min_90(
        self, api_client, auth_headers, compte_bancaire, jeu_rapprochement, db
    ):
        resp = api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/auto",
            headers=auth_headers,
            json={"score_min": 90, "dry_run": False},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["matched"] == 3
        assert data["skipped"] == 0

        rapps = db.query(models.RapprochementBancaire).all()
        assert len(rapps) == 3
        assert all(r.mode == models.ModeRapprochement.AUTO for r in rapps)

    def test_dry_run_ne_modifie_pas_la_base(
        self, api_client, auth_headers, compte_bancaire, jeu_rapprochement, db
    ):
        resp = api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/auto",
            headers=auth_headers,
            json={"score_min": 90, "dry_run": True},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["matched"] == 3
        assert db.query(models.RapprochementBancaire).count() == 0
        assert db.query(models.TransactionBancaire).filter(
            models.TransactionBancaire.is_reconciled == True  # noqa: E712
        ).count() == 0

    def test_idempotence_double_execution(
        self, api_client, auth_headers, compte_bancaire, jeu_rapprochement, db
    ):
        url = f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/auto"
        body = {"score_min": 90, "dry_run": False}

        r1 = api_client.post(url, headers=auth_headers, json=body)
        assert r1.status_code == 200
        assert r1.json()["data"]["matched"] == 3

        r2 = api_client.post(url, headers=auth_headers, json=body)
        assert r2.status_code == 200
        assert r2.json()["data"]["matched"] == 0
        assert db.query(models.RapprochementBancaire).count() == 3

    def test_audit_log_auto(self, api_client, auth_headers, compte_bancaire, jeu_rapprochement, db):
        api_client.post(
            f"/api/comptes-bancaires/{compte_bancaire.id}/rapprochement/auto",
            headers=auth_headers,
            json={"score_min": 90, "dry_run": False},
        )
        audit = db.query(models.AuditLog).filter(
            models.AuditLog.resource_type == "RapprochementBancaire"
        ).first()
        assert audit is not None
        assert "3 match" in audit.details


class TestRapprochementManuel:
    def test_refuse_montant_incoherent(
        self, api_client, auth_headers, jeu_rapprochement, db
    ):
        tx = jeu_rapprochement["tx4"]
        lg = jeu_rapprochement["lg4"]
        resp = api_client.patch(
            f"/api/transactions/{tx.id}/reconcilier?ligne_ecriture_id={lg.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 400
        body = resp.json()
        err = body.get("detail") or body.get("message") or str(body)
        assert "Montant incohérent" in err

    def test_force_permet_montant_incoherent(
        self, api_client, auth_headers, jeu_rapprochement, db
    ):
        tx = jeu_rapprochement["tx4"]
        lg = jeu_rapprochement["lg4"]
        resp = api_client.patch(
            f"/api/transactions/{tx.id}/reconcilier?ligne_ecriture_id={lg.id}&force=true",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        db.refresh(tx)
        assert tx.is_reconciled is True
        rap = db.query(models.RapprochementBancaire).filter(
            models.RapprochementBancaire.transaction_id == tx.id
        ).first()
        assert rap.mode == models.ModeRapprochement.MANUEL
