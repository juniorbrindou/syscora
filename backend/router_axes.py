from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/axes", tags=["Axes analytiques"])

_require_write  = Depends(PermissionChecker(Permission.AXES_WRITE))
_require_delete = Depends(PermissionChecker(Permission.AXES_DELETE))


@router.get("", response_model=schemas.PaginatedResponse[schemas.AxeResponse])
def list_axes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _=Depends(PermissionChecker(Permission.AXES_READ)),
):
    q = db.query(models.AxeAnalytique).order_by(models.AxeAnalytique.code)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.AxeResponse](
        data=[schemas.AxeResponse.model_validate(a) for a in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.AxeResponse], status_code=status.HTTP_201_CREATED)
def create_axe(
    axe: schemas.AxeCreate,
    db: Session = Depends(get_db),
    _=_require_write,
):
    if db.query(models.AxeAnalytique).filter(models.AxeAnalytique.code == axe.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_D_AXE_EST_DEJA_UTILISE)
    db_axe = models.AxeAnalytique(**axe.model_dump())
    db.add(db_axe)
    db.commit()
    db.refresh(db_axe)
    return schemas.ApiResponse[schemas.AxeResponse](
        data=schemas.AxeResponse.model_validate(db_axe),
        message=SuccessMsg.AXE_ANALYTIQUE_CREE_AVEC_SUCCES,
    )


@router.put("/{axe_id}", response_model=schemas.ApiResponse[schemas.AxeResponse])
def update_axe(
    axe_id: int,
    axe: schemas.AxeUpdate,
    db: Session = Depends(get_db),
    _=_require_write,
):
    db_axe = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == axe_id).first()
    if not db_axe:
        raise HTTPException(status_code=404, detail=ErrorMsg.AXE_INTROUVABLE)
    for field, value in axe.model_dump(exclude_none=True).items():
        setattr(db_axe, field, value)
    db.commit()
    db.refresh(db_axe)
    return schemas.ApiResponse[schemas.AxeResponse](
        data=schemas.AxeResponse.model_validate(db_axe),
        message=SuccessMsg.AXE_ANALYTIQUE_MIS_A_JOUR,
    )


@router.delete("/{axe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_axe(
    axe_id: int,
    db: Session = Depends(get_db),
    _=_require_delete,
):
    db_axe = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == axe_id).first()
    if not db_axe:
        raise HTTPException(status_code=404, detail=ErrorMsg.AXE_INTROUVABLE)
    db_axe.is_active = False
    db.commit()
