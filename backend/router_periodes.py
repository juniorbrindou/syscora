from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user, require_admin
from database import get_db

router = APIRouter(prefix="/periodes", tags=["Périodes Comptables"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class PeriodeCreate(BaseModel):
    libelle: str
    exercice: int
    mois_debut: int
    mois_fin: int

    @field_validator("mois_debut", "mois_fin")
    @classmethod
    def mois_valid(cls, v: int) -> int:
        if v < 1 or v > 12:
            raise ValueError("Le mois doit être entre 1 et 12")
        return v

    @field_validator("exercice")
    @classmethod
    def exercice_valid(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError("L'exercice doit être une année valide")
        return v


class PeriodeResponse(BaseModel):
    id: int
    libelle: str
    exercice: int
    mois_debut: int
    mois_fin: int
    is_closed: bool
    closed_at: datetime | None
    closed_by_id: int | None

    model_config = {"from_attributes": True}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=schemas.PaginatedResponse[PeriodeResponse])
def list_periodes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    exercice: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.PeriodeComptable).order_by(
        models.PeriodeComptable.exercice.desc(),
        models.PeriodeComptable.mois_debut.desc(),
    )
    if exercice:
        q = q.filter(models.PeriodeComptable.exercice == exercice)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[PeriodeResponse](
        data=[PeriodeResponse.model_validate(p) for p in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[PeriodeResponse], status_code=status.HTTP_201_CREATED)
def create_periode(
    data: PeriodeCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if data.mois_debut > data.mois_fin:
        raise HTTPException(status_code=400, detail="Le mois de début doit être ≤ au mois de fin")

    # Vérifier chevauchement
    existante = db.query(models.PeriodeComptable).filter(
        models.PeriodeComptable.exercice == data.exercice,
        models.PeriodeComptable.mois_debut <= data.mois_fin,
        models.PeriodeComptable.mois_fin >= data.mois_debut,
    ).first()
    if existante:
        raise HTTPException(
            status_code=400,
            detail=f"Chevauchement avec la période '{existante.libelle}' ({existante.mois_debut}–{existante.mois_fin})"
        )

    periode = models.PeriodeComptable(**data.model_dump())
    db.add(periode)
    db.commit()
    db.refresh(periode)
    return schemas.ApiResponse(data=PeriodeResponse.model_validate(periode), message="Période créée")


@router.patch("/{periode_id}/cloturer", response_model=schemas.ApiResponse[PeriodeResponse])
def cloturer_periode(
    periode_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """
    Clôture une période comptable.
    Verrouille toutes les écritures GL dont la date tombe dans la période.
    """
    periode = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.id == periode_id).first()
    if not periode:
        raise HTTPException(status_code=404, detail="Période introuvable")
    if periode.is_closed:
        raise HTTPException(status_code=400, detail="Période déjà clôturée")

    from datetime import date
    debut = datetime(periode.exercice, periode.mois_debut, 1, tzinfo=timezone.utc)
    if periode.mois_fin == 12:
        fin = datetime(periode.exercice, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
    else:
        fin = datetime(periode.exercice, periode.mois_fin + 1, 1, tzinfo=timezone.utc)

    # Verrouiller toutes les écritures GL dans cette période
    ecritures = db.query(models.EcritureGrandLivre).filter(
        models.EcritureGrandLivre.date_ecriture >= debut,
        models.EcritureGrandLivre.date_ecriture < fin,
        models.EcritureGrandLivre.is_locked == False,
    ).all()

    count = len(ecritures)
    for e in ecritures:
        e.is_locked = True

    periode.is_closed = True
    periode.closed_at = datetime.now(timezone.utc)
    periode.closed_by_id = current_user.id

    db.commit()
    db.refresh(periode)
    return schemas.ApiResponse(
        data=PeriodeResponse.model_validate(periode),
        message=f"Période clôturée — {count} écriture(s) verrouillée(s)",
    )


@router.get("/{periode_id}", response_model=schemas.ApiResponse[PeriodeResponse])
def get_periode(
    periode_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    periode = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.id == periode_id).first()
    if not periode:
        raise HTTPException(status_code=404, detail="Période introuvable")
    return schemas.ApiResponse(data=PeriodeResponse.model_validate(periode))
