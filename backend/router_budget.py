from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user, require_admin
from database import get_db

router = APIRouter(prefix="/budgets", tags=["Budget"])


# ── Schemas Budget ────────────────────────────────────────────────────────────

class LigneBudgetCreate(BaseModel):
    compte_id: int
    axe_id: Optional[int] = None
    montant_prevu: Decimal
    notes: Optional[str] = None


class LigneBudgetResponse(BaseModel):
    id: int
    compte_id: int
    axe_id: Optional[int]
    montant_prevu: Decimal
    notes: Optional[str]
    compte: Optional[schemas.CompteGeneralResponse] = None
    axe: Optional[schemas.AxeResponse] = None

    model_config = {"from_attributes": True}


class BudgetCreate(BaseModel):
    libelle: str
    exercice: int
    type: str = "ANNUEL"  # ANNUEL | TRIMESTRIEL | MENSUEL
    lignes: List[LigneBudgetCreate] = []

    @field_validator("exercice")
    @classmethod
    def exercice_valid(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError("L'exercice doit être une année entre 2000 et 2100")
        return v

    @field_validator("type")
    @classmethod
    def type_valid(cls, v: str) -> str:
        if v not in ("ANNUEL", "TRIMESTRIEL", "MENSUEL"):
            raise ValueError("Le type doit être ANNUEL, TRIMESTRIEL ou MENSUEL")
        return v


class BudgetResponse(BaseModel):
    id: int
    libelle: str
    exercice: int
    type: str
    is_locked: bool
    user_id: int
    created_at: str
    lignes: List[LigneBudgetResponse] = []

    model_config = {"from_attributes": True}


class BudgetVsReelItem(BaseModel):
    compte_id: int
    compte_numero: str
    compte_libelle: str
    montant_prevu: Decimal
    montant_realise: Decimal
    ecart: Decimal
    taux_realisation: Optional[float]


class BudgetVsReelResponse(BaseModel):
    budget_id: int
    exercice: int
    lignes: List[BudgetVsReelItem]
    total_prevu: Decimal
    total_realise: Decimal
    ecart_total: Decimal


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=schemas.PaginatedResponse[BudgetResponse])
def list_budgets(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    exercice: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Budget).order_by(models.Budget.exercice.desc())
    if exercice:
        q = q.filter(models.Budget.exercice == exercice)
    total = q.count()
    items = q.options(
        joinedload(models.Budget.lignes)
        .joinedload(models.LigneBudget.compte),
        joinedload(models.Budget.lignes)
        .joinedload(models.LigneBudget.axe),
    ).offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[BudgetResponse](
        data=[BudgetResponse.model_validate(b) for b in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[BudgetResponse], status_code=status.HTTP_201_CREATED)
def create_budget(
    data: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    for l in data.lignes:
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == l.compte_id).first():
            raise HTTPException(status_code=404, detail=f"Compte général {l.compte_id} introuvable")
        if l.axe_id and not db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == l.axe_id).first():
            raise HTTPException(status_code=404, detail=f"Axe analytique {l.axe_id} introuvable")

    budget = models.Budget(
        libelle=data.libelle,
        exercice=data.exercice,
        type=data.type,
        user_id=current_user.id,
    )
    db.add(budget)
    db.flush()

    for l in data.lignes:
        ligne = models.LigneBudget(
            budget_id=budget.id,
            compte_id=l.compte_id,
            axe_id=l.axe_id,
            montant_prevu=l.montant_prevu,
            notes=l.notes,
        )
        db.add(ligne)

    db.commit()
    db.refresh(budget)

    result = (
        db.query(models.Budget)
        .options(
            joinedload(models.Budget.lignes).joinedload(models.LigneBudget.compte),
            joinedload(models.Budget.lignes).joinedload(models.LigneBudget.axe),
        )
        .filter(models.Budget.id == budget.id)
        .first()
    )
    return schemas.ApiResponse(data=BudgetResponse.model_validate(result), message="Budget créé avec succès")


@router.get("/{budget_id}", response_model=schemas.ApiResponse[BudgetResponse])
def get_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    budget = (
        db.query(models.Budget)
        .options(
            joinedload(models.Budget.lignes).joinedload(models.LigneBudget.compte),
            joinedload(models.Budget.lignes).joinedload(models.LigneBudget.axe),
        )
        .filter(models.Budget.id == budget_id)
        .first()
    )
    if not budget:
        raise HTTPException(status_code=404, detail="Budget introuvable")
    return schemas.ApiResponse(data=BudgetResponse.model_validate(budget))


@router.get("/{budget_id}/comparaison", response_model=schemas.ApiResponse[BudgetVsReelResponse])
def budget_vs_reel(
    budget_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """Compare le budget prévu aux réalisations du grand livre pour l'exercice."""
    budget = (
        db.query(models.Budget)
        .options(
            joinedload(models.Budget.lignes).joinedload(models.LigneBudget.compte),
        )
        .filter(models.Budget.id == budget_id)
        .first()
    )
    if not budget:
        raise HTTPException(status_code=404, detail="Budget introuvable")

    from datetime import datetime, timezone
    debut = datetime(budget.exercice, 1, 1, tzinfo=timezone.utc)
    fin = datetime(budget.exercice, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    # Totaux réalisés par compte général depuis le grand livre
    realises = {}
    lignes_gl = (
        db.query(models.LigneEcriture)
        .join(models.EcritureGrandLivre)
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture <= fin,
            models.EcritureGrandLivre.is_locked == False,
        )
        .all()
    )
    for lg in lignes_gl:
        current = realises.get(lg.compte_id, Decimal("0"))
        realises[lg.compte_id] = current + Decimal(str(lg.debit)) - Decimal(str(lg.credit))

    result_lignes = []
    total_prevu = Decimal("0")
    total_realise = Decimal("0")

    for lb in budget.lignes:
        prevu = Decimal(str(lb.montant_prevu))
        realise = realises.get(lb.compte_id, Decimal("0"))
        ecart = realise - prevu
        taux = float(realise / prevu * 100) if prevu != 0 else None

        result_lignes.append(BudgetVsReelItem(
            compte_id=lb.compte_id,
            compte_numero=lb.compte.numero if lb.compte else "",
            compte_libelle=lb.compte.libelle if lb.compte else "",
            montant_prevu=prevu,
            montant_realise=realise,
            ecart=ecart,
            taux_realisation=taux,
        ))
        total_prevu += prevu
        total_realise += realise

    return schemas.ApiResponse(data=BudgetVsReelResponse(
        budget_id=budget.id,
        exercice=budget.exercice,
        lignes=result_lignes,
        total_prevu=total_prevu,
        total_realise=total_realise,
        ecart_total=total_realise - total_prevu,
    ))


@router.patch("/{budget_id}/lock", response_model=schemas.ApiResponse[None])
def lock_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget introuvable")
    budget.is_locked = True
    db.commit()
    return schemas.ApiResponse[None](message="Budget verrouillé")


@router.delete("/{budget_id}", response_model=schemas.ApiResponse[None])
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail="Budget introuvable")
    if budget.is_locked:
        raise HTTPException(status_code=400, detail="Budget verrouillé, impossible de supprimer")
    db.delete(budget)
    db.commit()
    return schemas.ApiResponse[None](message="Budget supprimé")
