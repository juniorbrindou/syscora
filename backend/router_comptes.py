from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/comptes", tags=["Comptes analytiques"])

_require_write  = Depends(PermissionChecker(Permission.COMPTES_WRITE))
_require_delete = Depends(PermissionChecker(Permission.COMPTES_DELETE))


@router.get("", response_model=schemas.PaginatedResponse[schemas.CompteResponse])
def list_comptes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _=Depends(PermissionChecker(Permission.COMPTES_READ)),
):
    q = db.query(models.CompteAnalytique).order_by(models.CompteAnalytique.code)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.CompteResponse](
        data=[schemas.CompteResponse.model_validate(c) for c in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.CompteResponse], status_code=status.HTTP_201_CREATED)
def create_compte(
    compte: schemas.CompteCreate,
    db: Session = Depends(get_db),
    _=_require_write,
):
    if db.query(models.CompteAnalytique).filter(models.CompteAnalytique.code == compte.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_DE_COMPTE_EST_DEJA_UTILISE)
    db_compte = models.CompteAnalytique(**compte.model_dump())
    db.add(db_compte)
    db.commit()
    db.refresh(db_compte)
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
        message=SuccessMsg.COMPTE_ANALYTIQUE_CREE_AVEC_SUCCES,
    )


@router.get("/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteResponse])
def get_compte(
    compte_id: int,
    db: Session = Depends(get_db),
    _=Depends(PermissionChecker(Permission.COMPTES_READ)),
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_INTROUVABLE)
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
    )


@router.put("/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteResponse])
def update_compte(
    compte_id: int,
    compte: schemas.CompteUpdate,
    db: Session = Depends(get_db),
    _=_require_write,
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_INTROUVABLE)
    for field, value in compte.model_dump(exclude_none=True).items():
        setattr(db_compte, field, value)
    db.commit()
    db.refresh(db_compte)
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
        message=SuccessMsg.COMPTE_ANALYTIQUE_MIS_A_JOUR,
    )


@router.delete("/{compte_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_compte(
    compte_id: int,
    db: Session = Depends(get_db),
    _=_require_delete,
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_INTROUVABLE)
    db_compte.is_active = False
    db.commit()
