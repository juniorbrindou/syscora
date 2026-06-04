from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user, require_admin
from database import get_db

router = APIRouter(tags=["Plan Comptable Général"])


# ── Classes comptables ────────────────────────────────────────────────────────

@router.get("/pcg/classes", response_model=schemas.ApiResponse[list[schemas.ClasseComptableResponse]])
def list_classes(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    classes = db.query(models.ClasseComptable).order_by(models.ClasseComptable.numero).all()
    return schemas.ApiResponse(data=[schemas.ClasseComptableResponse.model_validate(c) for c in classes])


# ── Comptes généraux ──────────────────────────────────────────────────────────

@router.get("/pcg/comptes", response_model=schemas.PaginatedResponse[schemas.CompteGeneralResponse])
def list_comptes_generaux(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    classe_id: int = Query(None),
    type: models.TypeCompteGeneral = Query(None),
    search: str = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = (
        db.query(models.CompteGeneral)
        .options(joinedload(models.CompteGeneral.classe))
        .order_by(models.CompteGeneral.numero)
    )
    if classe_id:
        q = q.filter(models.CompteGeneral.classe_id == classe_id)
    if type:
        q = q.filter(models.CompteGeneral.type == type)
    if search:
        q = q.filter(
            models.CompteGeneral.numero.ilike(f"%{search}%") |
            models.CompteGeneral.libelle.ilike(f"%{search}%")
        )
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.CompteGeneralResponse](
        data=[schemas.CompteGeneralResponse.model_validate(c) for c in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/pcg/comptes", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse], status_code=status.HTTP_201_CREATED)
def create_compte_general(
    data: schemas.CompteGeneralCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == data.numero).first():
        raise HTTPException(status_code=400, detail="Ce numéro de compte existe déjà")
    if not db.query(models.ClasseComptable).filter(models.ClasseComptable.id == data.classe_id).first():
        raise HTTPException(status_code=404, detail="Classe comptable introuvable")

    compte = models.CompteGeneral(**data.model_dump())
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return schemas.ApiResponse(
        data=schemas.CompteGeneralResponse.model_validate(compte),
        message="Compte créé avec succès",
    )


@router.get("/pcg/comptes/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse])
def get_compte_general(
    compte_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    compte = (
        db.query(models.CompteGeneral)
        .options(joinedload(models.CompteGeneral.classe))
        .filter(models.CompteGeneral.id == compte_id)
        .first()
    )
    if not compte:
        raise HTTPException(status_code=404, detail="Compte introuvable")
    return schemas.ApiResponse(data=schemas.CompteGeneralResponse.model_validate(compte))


@router.put("/pcg/comptes/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse])
def update_compte_general(
    compte_id: int,
    data: schemas.CompteGeneralUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    compte = db.query(models.CompteGeneral).filter(models.CompteGeneral.id == compte_id).first()
    if not compte:
        raise HTTPException(status_code=404, detail="Compte introuvable")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(compte, field, value)
    db.commit()
    db.refresh(compte)
    return schemas.ApiResponse(
        data=schemas.CompteGeneralResponse.model_validate(compte),
        message="Compte mis à jour",
    )


# ── Taux TVA ──────────────────────────────────────────────────────────────────

@router.get("/pcg/tva", response_model=schemas.ApiResponse[list[schemas.TauxTVAResponse]])
def list_taux_tva(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    taux = db.query(models.TauxTVA).filter(models.TauxTVA.is_active == True).order_by(models.TauxTVA.taux).all()
    return schemas.ApiResponse(data=[schemas.TauxTVAResponse.model_validate(t) for t in taux])


@router.post("/pcg/tva", response_model=schemas.ApiResponse[schemas.TauxTVAResponse], status_code=status.HTTP_201_CREATED)
def create_taux_tva(
    data: schemas.TauxTVACreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    tva = models.TauxTVA(**data.model_dump())
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return schemas.ApiResponse(data=schemas.TauxTVAResponse.model_validate(tva), message="Taux TVA créé")
