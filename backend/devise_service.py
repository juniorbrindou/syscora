"""Devise, pays et libellés régionaux de la société (FCFA / SYSCOHADA vs EUR / PCG)."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

import models
from plan_compte_service import get_active_plan

# code ISO → (symbole affiché, décimales)
DEVISES = {
    "XOF": ("F CFA", 0),
    "XAF": ("F CFA", 0),
    "EUR": ("€", 2),
    "USD": ("$", 2),
}


def resolve_devise(db: Session, parametres: models.ParametresSociete | None = None) -> str:
    if parametres is not None and parametres.devise:
        return parametres.devise
    return "XOF" if get_active_plan(db) == models.PlanComptable.SYSCOHADA else "EUR"


def resolve_pays(db: Session, parametres: models.ParametresSociete | None = None) -> str:
    if parametres is not None and parametres.pays:
        return parametres.pays
    return "CI" if get_active_plan(db) == models.PlanComptable.SYSCOHADA else "FR"


def symbole(devise: str) -> str:
    return DEVISES.get(devise, (devise, 2))[0]


def decimales(devise: str) -> int:
    return DEVISES.get(devise, (devise, 2))[1]


def arrondir(db: Session, montant) -> Decimal:
    """Arrondit au nombre de décimales de la devise de la société (le F CFA n'a pas de centimes)."""
    devise = resolve_devise(db, db.query(models.ParametresSociete).first())
    return Decimal(str(montant)).quantize(Decimal(1).scaleb(-decimales(devise)), rounding=ROUND_HALF_UP)
