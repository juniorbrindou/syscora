"""Validation métier des écritures du grand livre (équilibre débit/crédit)."""
from decimal import Decimal
from typing import Protocol, Sequence

TOLERANCE_EQUILIBRE = Decimal("0.01")


class LigneMontants(Protocol):
    debit: Decimal
    credit: Decimal


def assert_ecriture_equilibree(lignes: Sequence[LigneMontants]) -> None:
    """
    Vérifie qu'une écriture GL respecte les règles comptables :
    - au moins 2 lignes ;
    - pas de débit et crédit simultanés sur une même ligne ;
    - total débit ≈ total crédit (tolérance 0,01 €).
    """
    if len(lignes) < 2:
        raise ValueError("Une écriture comptable doit avoir au moins 2 lignes")

    for i, ligne in enumerate(lignes, start=1):
        debit = Decimal(str(ligne.debit))
        credit = Decimal(str(ligne.credit))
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
