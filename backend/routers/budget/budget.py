from messages import ErrorMsg, SuccessMsg
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from budget_service import aggregate_realise_by_compte, compute_realise, exercice_bounds
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker
from revision_budget_service import build_ligne_revision, next_revision_numero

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
    created_at: datetime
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


class BudgetComparaisonMeta(BaseModel):
    approximation_analytique: bool
    exercice_debut: str
    exercice_fin: str


class BudgetVsReelResponse(BaseModel):
    budget_id: int
    exercice: int
    lignes: List[BudgetVsReelItem]
    total_prevu: Decimal
    total_realise: Decimal
    ecart_total: Decimal
    meta: BudgetComparaisonMeta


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
    http_request: Request,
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

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="Budget",
        resource_id=str(budget.id),
        details=f"Création budget {data.libelle} ({data.exercice})",
        ip_address=get_client_ip(http_request),
    )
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
    return schemas.ApiResponse(data=BudgetResponse.model_validate(result), message=SuccessMsg.BUDGET_CREE_AVEC_SUCCES)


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
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)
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
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)

    debut, fin = exercice_bounds(budget.exercice)
    realises_by_compte = aggregate_realise_by_compte(db, debut, fin)

    result_lignes = []
    total_prevu = Decimal("0")
    total_realise = Decimal("0")
    approximation_analytique = False

    for lb in budget.lignes:
        prevu = Decimal(str(lb.montant_prevu))
        realise_result = compute_realise(db, lb, realises_by_compte, debut, fin)
        realise = realise_result.montant
        if realise_result.approximation:
            approximation_analytique = True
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
        meta=BudgetComparaisonMeta(
            approximation_analytique=approximation_analytique,
            exercice_debut=debut.date().isoformat(),
            exercice_fin=fin.date().isoformat(),
        ),
    ))


@router.patch("/{budget_id}/lock", response_model=schemas.ApiResponse[None])
def lock_budget(
    budget_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.BUDGETS_WRITE)),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)
    budget.is_locked = True
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="Budget",
        resource_id=str(budget_id),
        details=f"Verrouillage budget {budget.libelle}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.BUDGET_VERROUILLE)


@router.get("/{budget_id}/revisions", response_model=schemas.PaginatedResponse[schemas.RevisionBudgetResponse])
def list_revisions(
    budget_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)

    q = (
        db.query(models.RevisionBudget)
        .filter(models.RevisionBudget.budget_id == budget_id)
        .order_by(models.RevisionBudget.created_at.desc())
    )
    total = q.count()
    items = q.options(joinedload(models.RevisionBudget.lignes)).offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.RevisionBudgetResponse](
        data=[schemas.RevisionBudgetResponse.model_validate(r) for r in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post(
    "/{budget_id}/revisions",
    response_model=schemas.ApiResponse[schemas.RevisionBudgetResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_revision(
    budget_id: int,
    data: schemas.RevisionBudgetCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.BUDGETS_WRITE)),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)
    if not budget.is_locked:
        raise HTTPException(
            status_code=400,
            detail=ErrorMsg.LE_BUDGET_DOIT_ETRE_VERROUILLE_POUR_CREER_UNE,
        )
    if not data.lignes:
        raise HTTPException(status_code=400, detail=ErrorMsg.AU_MOINS_UNE_LIGNE_DE_REVISION_EST_REQUISE)

    revision = models.RevisionBudget(
        budget_id=budget.id,
        numero=next_revision_numero(db, budget.id),
        libelle=data.libelle,
        commentaire=data.commentaire,
        statut=models.StatutRevisionBudget.BROUILLON.value,
        user_id=current_user.id,
    )
    db.add(revision)
    db.flush()

    for ligne_data in data.lignes:
        ligne = build_ligne_revision(db, budget, ligne_data)
        ligne.revision_id = revision.id
        db.add(ligne)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="RevisionBudget",
        resource_id=str(revision.id),
        details=f"Création révision {revision.numero} sur budget {budget.libelle}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(revision)

    result = (
        db.query(models.RevisionBudget)
        .options(joinedload(models.RevisionBudget.lignes))
        .filter(models.RevisionBudget.id == revision.id)
        .first()
    )
    return schemas.ApiResponse(
        data=schemas.RevisionBudgetResponse.model_validate(result),
        message=SuccessMsg.REVISION_CREEE_EN_BROUILLON,
    )


@router.delete("/{budget_id}", response_model=schemas.ApiResponse[None])
def delete_budget(
    budget_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.BUDGETS_WRITE)),
):
    budget = db.query(models.Budget).filter(models.Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(status_code=404, detail=ErrorMsg.BUDGET_INTROUVABLE)
    if budget.is_locked:
        raise HTTPException(status_code=400, detail=ErrorMsg.BUDGET_VERROUILLE_IMPOSSIBLE_DE_SUPPRIMER)
    libelle = budget.libelle
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="Budget",
        resource_id=str(budget_id),
        details=f"Suppression budget {libelle}",
        ip_address=get_client_ip(http_request),
    )
    db.delete(budget)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.BUDGET_SUPPRIME)
