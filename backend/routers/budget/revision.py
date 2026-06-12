from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker
from revision_budget_service import apply_revision_to_budget

router = APIRouter(prefix="/revisions", tags=["Révisions budgétaires"])


def _load_revision(db: Session, revision_id: int) -> models.RevisionBudget:
    revision = (
        db.query(models.RevisionBudget)
        .options(joinedload(models.RevisionBudget.lignes))
        .filter(models.RevisionBudget.id == revision_id)
        .first()
    )
    if not revision:
        raise HTTPException(status_code=404, detail=ErrorMsg.REVISION_INTROUVABLE)
    return revision


@router.get("/{revision_id}", response_model=schemas.ApiResponse[schemas.RevisionBudgetResponse])
def get_revision(
    revision_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    revision = _load_revision(db, revision_id)
    return schemas.ApiResponse(data=schemas.RevisionBudgetResponse.model_validate(revision))


@router.patch("/{revision_id}/valider", response_model=schemas.ApiResponse[schemas.RevisionBudgetResponse])
def valider_revision(
    revision_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.BUDGETS_WRITE)),
):
    revision = _load_revision(db, revision_id)

    if revision.statut != models.StatutRevisionBudget.BROUILLON.value:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEULE_UNE_REVISION_EN_BROUILLON_PEUT_ETRE_VALIDEE)

    apply_revision_to_budget(db, revision)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="RevisionBudget",
        resource_id=str(revision.id),
        details=f"Validation révision {revision.numero} sur budget {revision.budget_id}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(revision)

    return schemas.ApiResponse(
        data=schemas.RevisionBudgetResponse.model_validate(revision),
        message=SuccessMsg.REVISION_VALIDEE_ET_APPLIQUEE_AU_BUDGET,
    )


@router.patch("/{revision_id}/annuler", response_model=schemas.ApiResponse[schemas.RevisionBudgetResponse])
def annuler_revision(
    revision_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.BUDGETS_WRITE)),
):
    revision = _load_revision(db, revision_id)

    if revision.statut != models.StatutRevisionBudget.BROUILLON.value:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEULE_UNE_REVISION_EN_BROUILLON_PEUT_ETRE_ANNULEE)

    revision.statut = models.StatutRevisionBudget.ANNULEE.value

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="RevisionBudget",
        resource_id=str(revision.id),
        details=f"Annulation révision {revision.numero}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(revision)

    return schemas.ApiResponse(
        data=schemas.RevisionBudgetResponse.model_validate(revision),
        message=SuccessMsg.REVISION_ANNULEE,
    )
