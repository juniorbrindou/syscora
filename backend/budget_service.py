"""Calcul du réalisé budgétaire à partir du grand livre et de l'analytique."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session

from ecritures_filtres import hors_cloture
import models
from models import SensEcriture
from plan_compte_service import get_active_plan


@dataclass
class RealiseResult:
    montant: Decimal
    approximation: bool


def exercice_bounds(exercice: int) -> tuple[datetime, datetime]:
    debut = datetime(exercice, 1, 1, tzinfo=timezone.utc)
    fin = datetime(exercice, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
    return debut, fin


def montant_realise_sign(debit: Decimal, credit: Decimal, numero_compte: str) -> Decimal:
    """Solde orienté selon la classe PCG du compte."""
    if numero_compte.startswith(("6", "2", "3", "5")):
        return debit - credit
    if numero_compte.startswith(("7", "1", "4")):
        return credit - debit
    return debit - credit


def aggregate_realise_by_compte(
    db: Session,
    debut: datetime,
    fin: datetime,
) -> dict[int, Decimal]:
    """Agrège le réalisé GL par compte_id (toutes écritures, locked ou non)."""
    rows = (
        db.query(
            models.LigneEcriture.compte_id,
            models.CompteGeneral.numero,
            func.coalesce(func.sum(models.LigneEcriture.debit), 0).label("total_debit"),
            func.coalesce(func.sum(models.LigneEcriture.credit), 0).label("total_credit"),
        )
        .join(models.EcritureGrandLivre)
        .join(models.CompteGeneral, models.CompteGeneral.id == models.LigneEcriture.compte_id)
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture <= fin,
            hors_cloture(),
        )
        .group_by(models.LigneEcriture.compte_id, models.CompteGeneral.numero)
        .all()
    )
    return {
        compte_id: montant_realise_sign(
            Decimal(str(total_debit)),
            Decimal(str(total_credit)),
            numero,
        )
        for compte_id, numero, total_debit, total_credit in rows
    }


def _compte_analytique_filter(compte_general_id: int, numero_gl: str):
    """
    Filtre les comptes analytiques correspondant au compte général budgeté.

    Priorité :
    1) id analytique == compte_id budgétaire (quand les référentiels sont alignés),
    2) code analytique exact,
    3) fallback historique par préfixe.
    """
    return or_(
        models.EcritureAnalytique.compte_id == compte_general_id,
        and_(
            models.EcritureAnalytique.compte_id == models.CompteAnalytique.id,
            or_(
                models.CompteAnalytique.code == numero_gl,
                models.CompteAnalytique.code.startswith(numero_gl),
            ),
        ),
    )


def aggregate_realise_by_axe(
    db: Session,
    compte_general_id: int,
    numero_compte: str,
    axe_id: int,
    debut: datetime,
    fin: datetime,
) -> Decimal | None:
    """
    Somme ventilée sur l'axe via RepartitionLigne.
    Retourne None si aucune ventilation analytique sur la période.
    """
    signed_sum = case(
        (
            models.EcritureAnalytique.sens == SensEcriture.DEBIT,
            models.RepartitionLigne.montant_reparti,
        ),
        else_=-models.RepartitionLigne.montant_reparti,
    )
    if numero_compte.startswith(("7", "1", "4")):
        signed_sum = case(
            (
                models.EcritureAnalytique.sens == SensEcriture.CREDIT,
                models.RepartitionLigne.montant_reparti,
            ),
            else_=-models.RepartitionLigne.montant_reparti,
        )

    row = (
        db.query(
            func.count(models.RepartitionLigne.id).label("nb"),
            func.coalesce(func.sum(signed_sum), 0).label("total"),
        )
        .join(models.RepartitionAnalytique)
        .join(models.EcritureAnalytique)
        .join(models.CompteAnalytique)
        .filter(
            models.RepartitionLigne.axe_id == axe_id,
            models.EcritureAnalytique.date_ecriture >= debut,
            models.EcritureAnalytique.date_ecriture <= fin,
            _compte_analytique_filter(compte_general_id, numero_compte),
        )
        .one()
    )
    if row.nb == 0:
        return None
    return Decimal(str(row.total))


def realise_compte(db: Session, compte: models.CompteGeneral | None, realises_by_compte: dict[int, Decimal]) -> Decimal:
    """Réalisé GL d'un compte budgété. Un budget saisi sous un autre plan que le plan actif (ex. 601000 PCG alors que le
    grand livre est en SYSCOHADA) retrouve ses équivalents par radical de numéro (601000 -> 601, 6011…)."""
    if compte is None:
        return Decimal("0")
    total = realises_by_compte.get(compte.id, Decimal("0"))
    plan = get_active_plan(db).value
    if compte.chart_of_accounts == plan:
        return total
    stem = compte.numero.rstrip("0")
    if len(stem) < 3:
        stem = compte.numero[:3]
    ids = [i for (i,) in db.query(models.CompteGeneral.id).filter(
        models.CompteGeneral.chart_of_accounts == plan, models.CompteGeneral.numero.like(f"{stem}%"))]
    return total + sum((realises_by_compte.get(i, Decimal("0")) for i in ids), Decimal("0"))


def compute_realise(
    db: Session,
    ligne_budget: models.LigneBudget,
    realises_by_compte: dict[int, Decimal],
    debut: datetime,
    fin: datetime,
) -> RealiseResult:
    """Calcule le montant réalisé pour une ligne de budget."""
    numero = ligne_budget.compte.numero if ligne_budget.compte else ""
    compte_realise = realise_compte(db, ligne_budget.compte, realises_by_compte)

    if ligne_budget.axe_id is None:
        return RealiseResult(montant=compte_realise, approximation=False)

    axe_realise = aggregate_realise_by_axe(
        db,
        ligne_budget.compte_id,
        numero,
        ligne_budget.axe_id,
        debut,
        fin,
    )
    if axe_realise is not None:
        return RealiseResult(montant=axe_realise, approximation=False)

    return RealiseResult(montant=compte_realise, approximation=True)
