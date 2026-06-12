"""Router exercices comptables — TICKET-121."""
from messages import ErrorMsg, SuccessMsg
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import schemas
from auth import get_current_user
from cloture_service import annuler_cloture_en_cours, executer_cloture, preview_cloture
from database import get_db
from models import ExerciceComptable, ExerciceStatut, User
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/exercices", tags=["Exercices Comptables"])

_require_read = PermissionChecker(Permission.EXERCICE_READ)
_require_write = PermissionChecker(Permission.EXERCICE_WRITE)
_require_cloture = PermissionChecker(Permission.EXERCICE_CLOTURE)


# ── Liste ─────────────────────────────────────────────────────────────────────

@router.get("/", response_model=schemas.PaginatedResponse[schemas.ExerciceComptableRead])
def list_exercices(
    annee: Optional[int] = Query(None),
    statut: Optional[ExerciceStatut] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(_require_read),
):
    q = db.query(ExerciceComptable)
    if annee is not None:
        q = q.filter(ExerciceComptable.annee == annee)
    if statut is not None:
        q = q.filter(ExerciceComptable.statut == statut)
    total = q.count()
    items = q.order_by(ExerciceComptable.annee.desc()).offset(skip).limit(limit).all()
    return schemas.PaginatedResponse(
        data=items,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


# ── Création ──────────────────────────────────────────────────────────────────

@router.post("/", response_model=schemas.ApiResponse[schemas.ExerciceComptableRead], status_code=201)
def create_exercice(
    body: schemas.ExerciceComptableCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_write),
):
    if body.date_debut >= body.date_fin:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.DATE_DEBUT_DOIT_ETRE_ANTERIEURE_A_DATE_FIN,
        )
    exercice = ExerciceComptable(
        annee=body.annee,
        date_debut=body.date_debut,
        date_fin=body.date_fin,
    )
    db.add(exercice)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Un exercice pour l'année {body.annee} existe déjà.",
        )
    db.refresh(exercice)
    return schemas.ApiResponse(data=exercice, message=SuccessMsg.EXERCICE_CREE)


# ── Détail ────────────────────────────────────────────────────────────────────

@router.get("/{exercice_id}", response_model=schemas.ApiResponse[schemas.ExerciceComptableRead])
def get_exercice(
    exercice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(_require_read),
):
    exercice = db.get(ExerciceComptable, exercice_id)
    if not exercice:
        raise HTTPException(status_code=404, detail=ErrorMsg.EXERCICE_INTROUVABLE)
    return schemas.ApiResponse(data=exercice)


# ── Mise à jour ───────────────────────────────────────────────────────────────

@router.put("/{exercice_id}", response_model=schemas.ApiResponse[schemas.ExerciceComptableRead])
def update_exercice(
    exercice_id: int,
    body: schemas.ExerciceComptableUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(_require_write),
):
    exercice = db.get(ExerciceComptable, exercice_id)
    if not exercice:
        raise HTTPException(status_code=404, detail=ErrorMsg.EXERCICE_INTROUVABLE)
    if exercice.statut != ExerciceStatut.OUVERT:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_EXERCICE_OUVERT_PEUT_ETRE_MODIFIE,
        )
    if body.date_debut is not None:
        exercice.date_debut = body.date_debut
    if body.date_fin is not None:
        exercice.date_fin = body.date_fin
    db.commit()
    db.refresh(exercice)
    return schemas.ApiResponse(data=exercice, message=SuccessMsg.EXERCICE_MIS_A_JOUR)


# ── Simulation (preview) ──────────────────────────────────────────────────────

@router.get("/{exercice_id}/preview-cloture", response_model=schemas.ApiResponse[schemas.PreviewClotureResponse])
def get_preview_cloture(
    exercice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(_require_read),
):
    result = preview_cloture(db, exercice_id)
    return schemas.ApiResponse(data=result)


# ── Clôture ───────────────────────────────────────────────────────────────────

@router.post("/{exercice_id}/cloture", response_model=schemas.ApiResponse[schemas.ExerciceComptableRead])
def cloture_exercice(
    exercice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_cloture),
):
    exercice = executer_cloture(db, exercice_id, current_user)
    return schemas.ApiResponse(data=exercice, message=f"Exercice {exercice.annee} clos avec succès")


# ── Annulation de clôture en cours ────────────────────────────────────────────

@router.post("/{exercice_id}/annuler-cloture", response_model=schemas.ApiResponse[schemas.ExerciceComptableRead])
def annuler_cloture(
    exercice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_cloture),
):
    exercice = annuler_cloture_en_cours(db, exercice_id, current_user)
    return schemas.ApiResponse(data=exercice, message=SuccessMsg.CLOTURE_ANNULEE_EXERCICE_REMIS_A_OUVERT)
