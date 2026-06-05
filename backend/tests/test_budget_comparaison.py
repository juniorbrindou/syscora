"""Tests comparaison budget vs réalisé — TICKET-007."""
from datetime import datetime, timezone
from decimal import Decimal

import pytest

import models
from budget_service import montant_realise_sign


@pytest.fixture()
def classe_produit(db):
    classe = models.ClasseComptable(numero=7, libelle="Comptes de produits")
    db.add(classe)
    db.commit()
    db.refresh(classe)
    return classe


@pytest.fixture()
def compte_charge(db, sample_classe):
    compte = models.CompteGeneral(
        numero="607000",
        libelle="Achats marchandises",
        type=models.TypeCompteGeneral.CHARGE,
        classe_id=sample_classe.id,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


@pytest.fixture()
def compte_produit(db, classe_produit):
    compte = models.CompteGeneral(
        numero="707000",
        libelle="Ventes marchandises",
        type=models.TypeCompteGeneral.PRODUIT,
        classe_id=classe_produit.id,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


@pytest.fixture()
def compte_banque(db):
    classe = models.ClasseComptable(numero=5, libelle="Comptes financiers")
    db.add(classe)
    db.flush()
    compte = models.CompteGeneral(
        numero="512000",
        libelle="Banque",
        type=models.TypeCompteGeneral.ACTIF,
        classe_id=classe.id,
    )
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return compte


def _creer_ecriture_gl(
    db,
    admin_user,
    journal,
    lignes: list[tuple[models.CompteGeneral, Decimal, Decimal]],
    *,
    is_locked: bool = False,
    date_ecriture: datetime | None = None,
):
    date_ecriture = date_ecriture or datetime(2026, 6, 15, tzinfo=timezone.utc)
    ecriture = models.EcritureGrandLivre(
        reference=f"GL-TEST-{date_ecriture.timestamp()}-{is_locked}",
        date_ecriture=date_ecriture,
        libelle="Écriture test budget",
        journal_id=journal.id,
        user_id=admin_user.id,
        is_locked=is_locked,
    )
    db.add(ecriture)
    db.flush()
    for compte, debit, credit in lignes:
        db.add(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte.id,
            debit=debit,
            credit=credit,
        ))
    db.commit()
    return ecriture


@pytest.fixture()
def budget_2026(db, admin_user, compte_charge, compte_produit, sample_axe):
    budget = models.Budget(
        libelle="Budget test 2026",
        exercice=2026,
        type="ANNUEL",
        user_id=admin_user.id,
    )
    db.add(budget)
    db.flush()
    db.add(models.LigneBudget(
        budget_id=budget.id,
        compte_id=compte_charge.id,
        montant_prevu=Decimal("5000"),
    ))
    db.add(models.LigneBudget(
        budget_id=budget.id,
        compte_id=compte_produit.id,
        montant_prevu=Decimal("10000"),
    ))
    db.add(models.LigneBudget(
        budget_id=budget.id,
        compte_id=compte_charge.id,
        axe_id=sample_axe.id,
        montant_prevu=Decimal("2000"),
    ))
    db.commit()
    db.refresh(budget)
    return budget


class TestMontantRealiseSign:
    def test_compte_charge_debit(self):
        assert montant_realise_sign(Decimal("1000"), Decimal("0"), "607000") == Decimal("1000")

    def test_compte_produit_credit(self):
        assert montant_realise_sign(Decimal("0"), Decimal("500"), "707000") == Decimal("500")


class TestBudgetComparaisonApi:
    def test_ecriture_verrouillee_incluse(
        self, api_client, auth_headers, db, admin_user, sample_journal,
        compte_charge, compte_banque, budget_2026,
    ):
        _creer_ecriture_gl(
            db, admin_user, sample_journal,
            [(compte_charge, Decimal("1000"), Decimal("0")), (compte_banque, Decimal("0"), Decimal("1000"))],
            is_locked=True,
        )

        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        charge_lignes = [l for l in data["lignes"] if l["compte_numero"] == "607000" and l["montant_prevu"] == "5000.00"]
        assert len(charge_lignes) == 1
        assert Decimal(charge_lignes[0]["montant_realise"]) == Decimal("1000")

    def test_compte_charge_debit_realise(
        self, api_client, auth_headers, db, admin_user, sample_journal,
        compte_charge, compte_banque, budget_2026,
    ):
        _creer_ecriture_gl(
            db, admin_user, sample_journal,
            [(compte_charge, Decimal("1000"), Decimal("0")), (compte_banque, Decimal("0"), Decimal("1000"))],
        )

        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        ligne = next(l for l in resp.json()["data"]["lignes"] if l["compte_numero"] == "607000" and l["montant_prevu"] == "5000.00")
        assert Decimal(ligne["montant_realise"]) == Decimal("1000")

    def test_compte_produit_credit_realise(
        self, api_client, auth_headers, db, admin_user, sample_journal,
        compte_produit, compte_banque, budget_2026,
    ):
        _creer_ecriture_gl(
            db, admin_user, sample_journal,
            [(compte_banque, Decimal("500"), Decimal("0")), (compte_produit, Decimal("0"), Decimal("500"))],
        )

        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        ligne = next(l for l in resp.json()["data"]["lignes"] if l["compte_numero"] == "707000")
        assert Decimal(ligne["montant_realise"]) == Decimal("500")

    def test_meta_exercice_et_structure(
        self, api_client, auth_headers, budget_2026,
    ):
        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "budget_id" in data
        assert "lignes" in data
        assert "total_prevu" in data
        assert "total_realise" in data
        assert "ecart_total" in data
        assert data["meta"]["exercice_debut"] == "2026-01-01"
        assert data["meta"]["exercice_fin"] == "2026-12-31"
        assert data["meta"]["approximation_analytique"] is True

    def test_ventilation_analytique_sans_approximation(
        self, api_client, auth_headers, db, admin_user, sample_axe, sample_compte_analytique,
        compte_charge, budget_2026,
    ):
        sample_compte_analytique.code = compte_charge.numero
        db.commit()

        ecriture_ana = models.EcritureAnalytique(
            reference="ANA-BUD-001",
            date_ecriture=datetime(2026, 3, 1, tzinfo=timezone.utc),
            libelle="Charge ventilée",
            montant=800.0,
            sens=models.SensEcriture.DEBIT,
            compte_id=sample_compte_analytique.id,
            axe_id=sample_axe.id,
            user_id=admin_user.id,
        )
        db.add(ecriture_ana)
        db.flush()
        repartition = models.RepartitionAnalytique(ecriture_id=ecriture_ana.id)
        db.add(repartition)
        db.flush()
        db.add(models.RepartitionLigne(
            repartition_id=repartition.id,
            axe_id=sample_axe.id,
            pourcentage=Decimal("100"),
            montant_reparti=Decimal("800"),
        ))
        db.commit()

        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        ligne_axe = next(l for l in data["lignes"] if l["montant_prevu"] == "2000.00")
        assert Decimal(ligne_axe["montant_realise"]) == Decimal("800")
        assert data["meta"]["approximation_analytique"] is False

    def test_ventilation_analytique_via_compte_id_sans_approximation(
        self, api_client, auth_headers, db, admin_user, sample_axe, sample_compte_analytique,
        compte_charge, budget_2026,
    ):
        # Cas cible TICKET-029: le mapping se fait via compte_id analytique,
        # même si le code analytique ne matche pas le numéro du compte général.
        sample_compte_analytique.code = "ANA-DIVERS"
        db.commit()

        ecriture_ana = models.EcritureAnalytique(
            reference="ANA-BUD-002",
            date_ecriture=datetime(2026, 4, 1, tzinfo=timezone.utc),
            libelle="Ventilation 100% via compte_id",
            montant=500.0,
            sens=models.SensEcriture.DEBIT,
            compte_id=sample_compte_analytique.id,
            axe_id=sample_axe.id,
            user_id=admin_user.id,
        )
        db.add(ecriture_ana)
        db.flush()
        repartition = models.RepartitionAnalytique(ecriture_id=ecriture_ana.id)
        db.add(repartition)
        db.flush()
        db.add(models.RepartitionLigne(
            repartition_id=repartition.id,
            axe_id=sample_axe.id,
            pourcentage=Decimal("100"),
            montant_reparti=Decimal("500"),
        ))
        db.commit()

        resp = api_client.get(f"/api/budgets/{budget_2026.id}/comparaison", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        ligne_axe = next(l for l in data["lignes"] if l["montant_prevu"] == "2000.00")
        assert Decimal(ligne_axe["montant_realise"]) == Decimal("500")
        assert data["meta"]["approximation_analytique"] is False
