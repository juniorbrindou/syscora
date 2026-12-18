"""Validation métier des écritures du grand livre (équilibre débit/crédit)."""
from decimal import Decimal
from typing import Protocol, Sequence

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

import models

TOLERANCE_EQUILIBRE = Decimal("0.01")


class LigneMontants(Protocol):
    debit: Decimal
    credit: Decimal


def assert_ecriture_equilibree(lignes: Sequence[LigneMontants]) -> None:
    """
    Vérifie qu'une écriture GL respecte les règles comptables :
    - au moins 2 lignes ;
    - pas de montant négatif ;
    - pas de débit et crédit simultanés sur une même ligne ;
    - total débit ≈ total crédit (tolérance 0,01 €).
    """
    if len(lignes) < 2:
        raise ValueError("Une écriture comptable doit avoir au moins 2 lignes")

    for i, ligne in enumerate(lignes, start=1):
        debit = Decimal(str(ligne.debit))
        credit = Decimal(str(ligne.credit))
        if debit < 0 or credit < 0:
            raise ValueError(f"Ligne {i} : montant négatif interdit")
        if debit > 0 and credit > 0:
            raise ValueError(f"Ligne {i} : débit et crédit simultanés interdits")

    total_debit = sum(Decimal(str(l.debit)) for l in lignes)
    total_credit = sum(Decimal(str(l.credit)) for l in lignes)

    if abs(total_debit - total_credit) > TOLERANCE_EQUILIBRE:
        raise ValueError(
            f"Écriture déséquilibrée : débit={total_debit}, crédit={total_credit}"
        )
    if total_debit == 0:
        raise ValueError("Montant total nul interdit")


def assert_lignes_plan_actif(
    db: Session,
    compte_ids: Sequence[int],
    plan: models.PlanComptable,
) -> None:
    """Empêche de poster des lignes GL sur un compte d'un autre plan."""
    if not compte_ids:
        return
    rows = db.query(models.CompteGeneral.id, models.CompteGeneral.chart_of_accounts).filter(
        models.CompteGeneral.id.in_(set(compte_ids))
    ).all()
    by_id = {row[0]: row[1] for row in rows}
    invalid = [cid for cid in compte_ids if by_id.get(cid) != plan.value]
    if invalid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Les comptes de l'écriture ne correspondent pas au plan actif "
                f"({plan.value}). IDs invalides: {sorted(set(invalid))}"
            ),
        )
