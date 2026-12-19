"""Non-régression des retours de test du 19 déc. (un bloc par point)."""
from datetime import datetime, timezone
from decimal import Decimal

import models
from models import CompteGeneral, TypeCompteGeneral


def _plan_syscohada_actif(db):
    db.add(models.GlobalSetting(key="plan_comptable", value="SYSCOHADA"))
    db.commit()


def _classe(db, numero):
    c = db.query(models.ClasseComptable).filter_by(numero=numero).first()
    if not c:
        c = models.ClasseComptable(numero=numero, libelle=f"Classe {numero}")
        db.add(c)
        db.flush()
    return c


# ── 1. Compte GL (classe 5) listé sous SYSCOHADA ────────────────────────────────

def test_1_comptes_classe_5_du_plan_actif(client, auth_headers, db):
    _plan_syscohada_actif(db)
    c5 = _classe(db, 5)
    for numero, libelle, plan in (("521", "Banques", "SYSCOHADA"), ("512000", "Banque PCG", "PCG"), ("601", "Achats", "SYSCOHADA")):
        db.add(CompteGeneral(numero=numero, libelle=libelle, type=TypeCompteGeneral.ACTIF, classe_id=c5.id, chart_of_accounts=plan))
    db.commit()
    r = client.get("/api/pcg/comptes?prefixe=5&limit=200", headers=auth_headers).json()
    assert [c["numero"] for c in r["data"]] == ["521"]


# ── 2. Rapprochement : banque liée à l'ancien plan, écritures sur le plan actif ─

def test_2_rapprochement_suit_le_plan_actif(client, auth_headers, db, admin_user, sample_journal):
    _plan_syscohada_actif(db)
    c5 = _classe(db, 5)
    c6 = _classe(db, 6)
    ancien = CompteGeneral(numero="512000", libelle="Banque PCG", type=TypeCompteGeneral.ACTIF, classe_id=c5.id, chart_of_accounts="PCG")
    actuel = CompteGeneral(numero="521", libelle="Banques", type=TypeCompteGeneral.ACTIF, classe_id=c5.id,
                           chart_of_accounts="SYSCOHADA", system_role=models.SystemAccountRole.BANQUE)
    charge = CompteGeneral(numero="601", libelle="Achats", type=TypeCompteGeneral.CHARGE, classe_id=c6.id, chart_of_accounts="SYSCOHADA")
    db.add_all([ancien, actuel, charge])
    db.flush()
    banque = models.CompteBancaire(code="BNP-01", libelle="BNP", compte_gl_id=ancien.id)
    db.add(banque)
    e = models.EcritureGrandLivre(reference="GL-T-1", date_ecriture=datetime(2026, 7, 1, tzinfo=timezone.utc), libelle="Virement client ACME",
                                  journal_id=sample_journal.id, user_id=admin_user.id)
    e.lignes = [models.LigneEcriture(compte_id=actuel.id, debit=Decimal("1500"), credit=Decimal("0")),
                models.LigneEcriture(compte_id=charge.id, debit=Decimal("0"), credit=Decimal("1500"))]
    db.add(e)
    db.flush()
    db.add(models.TransactionBancaire(compte_bancaire_id=banque.id, date_operation="2026-07-01", libelle="Virement client ACME",
                                      montant=Decimal("1500"), sens="CREDIT", reference_banque="TX-1"))
    db.commit()

    r = client.post(f"/api/comptes-bancaires/{banque.id}/rapprochement/suggestions", headers=auth_headers, json={}).json()["data"]
    assert len(r["suggestions"]) == 1
    auto = client.post(f"/api/comptes-bancaires/{banque.id}/rapprochement/auto", headers=auth_headers, json={"dry_run": True}).json()["data"]
    assert auto["matched"] == 1
