from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user
from database import get_db
from facturation_comptable import creer_comptes_auxiliaires_tiers
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/tiers", tags=["Tiers"])


@router.get("", response_model=schemas.PaginatedResponse[schemas.TiersResponse])
def list_tiers(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    type: models.TypeTiers = Query(None),
    search: str = Query(None),
    role: models.TypeTiers = Query(None, description="CLIENT ou FOURNISSEUR : inclut aussi les tiers LES_DEUX"),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Tiers).order_by(models.Tiers.code)
    if type:
        q = q.filter(models.Tiers.type == type)
    if role and role != models.TypeTiers.LES_DEUX:
        q = q.filter(models.Tiers.type.in_([role, models.TypeTiers.LES_DEUX]))
    if search:
        q = q.filter(
            models.Tiers.code.ilike(f"%{search}%") |
            models.Tiers.raison_sociale.ilike(f"%{search}%")
        )
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.TiersResponse](
        data=[schemas.TiersResponse.model_validate(t) for t in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.TiersResponse], status_code=status.HTTP_201_CREATED)
def create_tiers(
    data: schemas.TiersCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    if db.query(models.Tiers).filter(models.Tiers.code == data.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_TIERS_EXISTE_DEJA)

    _validate_comptes(db, data.compte_client_id, data.compte_fournisseur_id)

    tiers = models.Tiers(**data.model_dump())
    db.add(tiers)
    db.flush()
    creer_comptes_auxiliaires_tiers(db, tiers)
    db.commit()
    db.refresh(tiers)
    return schemas.ApiResponse(
        data=schemas.TiersResponse.model_validate(tiers),
        message=SuccessMsg.TIERS_CREE_AVEC_SUCCES,
    )


@router.get("/{tiers_id}", response_model=schemas.ApiResponse[schemas.TiersResponse])
def get_tiers(
    tiers_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    tiers = db.query(models.Tiers).filter(models.Tiers.id == tiers_id).first()
    if not tiers:
        raise HTTPException(status_code=404, detail=ErrorMsg.TIERS_INTROUVABLE)
    return schemas.ApiResponse(data=schemas.TiersResponse.model_validate(tiers))


@router.put("/{tiers_id}", response_model=schemas.ApiResponse[schemas.TiersResponse])
def update_tiers(
    tiers_id: int,
    data: schemas.TiersUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    tiers = db.query(models.Tiers).filter(models.Tiers.id == tiers_id).first()
    if not tiers:
        raise HTTPException(status_code=404, detail=ErrorMsg.TIERS_INTROUVABLE)

    updates = data.model_dump(exclude_none=True)
    _validate_comptes(
        db,
        updates.get("compte_client_id"),
        updates.get("compte_fournisseur_id"),
    )

    for field, value in updates.items():
        setattr(tiers, field, value)
    db.commit()
    db.refresh(tiers)
    return schemas.ApiResponse(
        data=schemas.TiersResponse.model_validate(tiers),
        message=SuccessMsg.TIERS_MIS_A_JOUR,
    )


@router.delete("/{tiers_id}", response_model=schemas.ApiResponse[None])
def delete_tiers(
    tiers_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TIERS_DELETE)),
):
    tiers = db.query(models.Tiers).filter(models.Tiers.id == tiers_id).first()
    if not tiers:
        raise HTTPException(status_code=404, detail=ErrorMsg.TIERS_INTROUVABLE)
    db.delete(tiers)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.TIERS_SUPPRIME)


def _validate_comptes(db: Session, client_id: int = None, fournisseur_id: int = None):
    if client_id and not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == client_id).first():
        raise HTTPException(status_code=404, detail=f"Compte client {client_id} introuvable")
    if fournisseur_id and not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == fournisseur_id).first():
        raise HTTPException(status_code=404, detail=f"Compte fournisseur {fournisseur_id} introuvable")
