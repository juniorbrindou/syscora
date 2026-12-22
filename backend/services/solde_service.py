"""Reste dû d'une facture : TTC − règlements − avoirs émis."""
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

import models

SEUIL = Decimal("0.01")


def total_regle(db: Session, facture_id: int) -> Decimal:
    v = db.query(func.coalesce(func.sum(models.Paiement.montant), 0)).filter(models.Paiement.facture_id == facture_id).scalar()
    return Decimal(str(v))


def total_avoirs(db: Session, facture_id: int, sauf_avoir_id: int | None = None) -> Decimal:
    q = db.query(func.coalesce(func.sum(models.Avoir.montant_ttc), 0)).filter(
        models.Avoir.facture_origine_id == facture_id, models.Avoir.statut == models.AvoirStatut.EMIS)
    if sauf_avoir_id:
        q = q.filter(models.Avoir.id != sauf_avoir_id)
    return Decimal(str(q.scalar()))


def reste_du(db: Session, facture: models.Facture) -> Decimal:
    return max(Decimal(str(facture.total_ttc)) - total_regle(db, facture.id) - total_avoirs(db, facture.id), Decimal("0"))


def actualiser_statut(db: Session, facture: models.Facture) -> None:
    """PAYEE quand un règlement existe et qu'il ne reste rien à encaisser ; sinon EMISE."""
    if facture.statut not in ("EMISE", "PAYEE"):
        return
    db.flush()
    soldee = total_regle(db, facture.id) > 0 and reste_du(db, facture) <= SEUIL
    facture.statut = "PAYEE" if soldee else "EMISE"
