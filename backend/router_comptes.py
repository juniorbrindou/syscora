from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user, RoleChecker
from database import get_db

router = APIRouter(prefix="/comptes", tags=["Comptes analytiques"])

# Authorization check for write operations
require_admin_or_manager = Depends(RoleChecker(models.RoleEnum.ADMIN, models.RoleEnum.MANAGER))


@router.get("", response_model=schemas.PaginatedResponse[schemas.CompteResponse])
def list_comptes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.CompteAnalytique).order_by(models.CompteAnalytique.code)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.CompteResponse](
        data=[schemas.CompteResponse.model_validate(c) for c in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post(
    "",
    response_model=schemas.ApiResponse[schemas.CompteResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_compte(
    compte: schemas.CompteCreate,
    db: Session = Depends(get_db),
    _=require_admin_or_manager,
):
    if db.query(models.CompteAnalytique).filter(models.CompteAnalytique.code == compte.code).first():
        raise HTTPException(status_code=400, detail="Ce code de compte est déjà utilisé")
    db_compte = models.CompteAnalytique(**compte.model_dump())
    db.add(db_compte)
    db.commit()
    db.refresh(db_compte)
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
        message="Compte analytique créé avec succès",
    )


@router.get("/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteResponse])
def get_compte(
    compte_id: int,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail="Compte introuvable")
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
    )


@router.put("/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteResponse])
def update_compte(
    compte_id: int,
    compte: schemas.CompteUpdate,
    db: Session = Depends(get_db),
    _=require_admin_or_manager,
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail="Compte introuvable")
    for field, value in compte.model_dump(exclude_none=True).items():
        setattr(db_compte, field, value)
    db.commit()
    db.refresh(db_compte)
    return schemas.ApiResponse[schemas.CompteResponse](
        data=schemas.CompteResponse.model_validate(db_compte),
        message="Compte analytique mis à jour",
    )


@router.delete("/{compte_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_compte(
    compte_id: int,
    db: Session = Depends(get_db),
    _=require_admin_or_manager,
):
    db_compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == compte_id).first()
    if not db_compte:
        raise HTTPException(status_code=404, detail="Compte introuvable")
    db_compte.is_active = False
    db.commit()

