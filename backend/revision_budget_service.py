"""Logique métier des révisions budgétaires (TICKET-004)."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
import schemas


def next_revision_numero(db: Session, budget_id: int) -> str:
    count = (
        db.query(func.count(models.RevisionBudget.id))
        .filter(models.RevisionBudget.budget_id == budget_id)
        .scalar()
    )
    return f"REV-{budget_id}-{(count or 0) + 1:03d}"


def build_ligne_revision(
    db: Session,
    budget: models.Budget,
    data: schemas.LigneRevisionCreate,
) -> models.LigneRevisionBudget:
    action = data.action

    if action in ("MODIFICATION", "SUPPRESSION"):
        if not data.ligne_budget_id:
            raise HTTPException(
                status_code=400,
                detail="ligne_budget_id requis pour MODIFICATION ou SUPPRESSION",
            )
        ligne = (
            db.query(models.LigneBudget)
            .filter(
                models.LigneBudget.id == data.ligne_budget_id,
                models.LigneBudget.budget_id == budget.id,
            )
            .first()
        )
        if not ligne:
            raise HTTPException(status_code=404, detail="Ligne budget introuvable")
        montant_avant = Decimal(str(ligne.montant_prevu))
        montant_apres = Decimal("0") if action == "SUPPRESSION" else data.montant_apres
        compte_id = ligne.compte_id
        axe_id = ligne.axe_id
    else:
        if data.ligne_budget_id is not None:
            raise HTTPException(status_code=400, detail="ligne_budget_id doit être null pour AJOUT")
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == data.compte_id).first():
            raise HTTPException(status_code=404, detail=f"Compte général {data.compte_id} introuvable")
        if data.axe_id and not db.query(models.AxeAnalytique).filter(
            models.AxeAnalytique.id == data.axe_id
        ).first():
            raise HTTPException(status_code=404, detail=f"Axe analytique {data.axe_id} introuvable")
        montant_avant = Decimal("0")
        montant_apres = data.montant_apres
        compte_id = data.compte_id
        axe_id = data.axe_id

    return models.LigneRevisionBudget(
        ligne_budget_id=data.ligne_budget_id if action != "AJOUT" else None,
        compte_id=compte_id,
        axe_id=axe_id,
        montant_avant=montant_avant,
        montant_apres=montant_apres,
        action=action,
    )


def apply_revision_to_budget(db: Session, revision: models.RevisionBudget) -> None:
    """Applique atomiquement les lignes de révision sur le budget parent."""
    budget = db.query(models.Budget).filter(models.Budget.id == revision.budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget parent introuvable")

    for lr in revision.lignes:
        if lr.action == models.ActionLigneRevision.AJOUT.value:
            db.add(
                models.LigneBudget(
                    budget_id=budget.id,
                    compte_id=lr.compte_id,
                    axe_id=lr.axe_id,
                    montant_prevu=lr.montant_apres,
                )
            )
        elif lr.action == models.ActionLigneRevision.MODIFICATION.value:
            ligne = db.query(models.LigneBudget).filter(models.LigneBudget.id == lr.ligne_budget_id).first()
            if not ligne:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ligne budget {lr.ligne_budget_id} introuvable",
                )
            ligne.montant_prevu = lr.montant_apres
        elif lr.action == models.ActionLigneRevision.SUPPRESSION.value:
            ligne = db.query(models.LigneBudget).filter(models.LigneBudget.id == lr.ligne_budget_id).first()
            if not ligne:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ligne budget {lr.ligne_budget_id} introuvable",
                )
            ligne.montant_prevu = Decimal("0")

    revision.statut = models.StatutRevisionBudget.VALIDEE.value
    revision.validated_at = datetime.now(timezone.utc)
