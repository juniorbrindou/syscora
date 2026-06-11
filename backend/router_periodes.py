from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from periode_service import (
    find_closed_later_periode,
    periode_bounds,
    unlock_ecritures_periode,
)
from permissions import Permission, PermissionChecker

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


class PeriodeReouvrirRequest(BaseModel):
    motif: str = Field(..., min_length=10, description="Motif documenté de la réouverture (min. 10 caractères)")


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
    _: models.User = Depends(PermissionChecker(Permission.PERIODES_WRITE)),
):
    if data.mois_debut > data.mois_fin:
        raise HTTPException(status_code=400, detail=ErrorMsg.LE_MOIS_DE_DEBUT_DOIT_ETRE_AU_MOIS)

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
    return schemas.ApiResponse(data=PeriodeResponse.model_validate(periode), message=SuccessMsg.PERIODE_CREEE)


@router.patch("/{periode_id}/cloturer", response_model=schemas.ApiResponse[PeriodeResponse])
def cloturer_periode(
    periode_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.PERIODES_WRITE)),
):
    """
    Clôture une période comptable.
    Verrouille toutes les écritures GL dont la date tombe dans la période.
    """
    periode = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.id == periode_id).first()
    if not periode:
        raise HTTPException(status_code=404, detail=ErrorMsg.PERIODE_INTROUVABLE)
    if periode.is_closed:
        raise HTTPException(status_code=400, detail=ErrorMsg.PERIODE_DEJA_CLOTUREE)

    from datetime import date
    debut, fin = periode_bounds(periode)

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

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="PeriodeComptable",
        resource_id=str(periode_id),
        details=f"Clôture période {periode.libelle} — {count} écriture(s) verrouillée(s)",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(periode)
    return schemas.ApiResponse(
        data=PeriodeResponse.model_validate(periode),
        message=f"Période clôturée — {count} écriture(s) verrouillée(s)",
    )


@router.patch("/{periode_id}/reouvrir", response_model=schemas.ApiResponse[PeriodeResponse])
def reouvrir_periode(
    periode_id: int,
    body: PeriodeReouvrirRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.PERIODES_WRITE)),
):
    """
    Réouvre une période comptable clôturée.
    Déverrouille les écritures GL de la plage et remet is_closed à False.
    Refusé si une période ultérieure du même exercice est encore clôturée.
    """
    periode = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.id == periode_id).first()
    if not periode:
        raise HTTPException(status_code=404, detail=ErrorMsg.PERIODE_INTROUVABLE)
    if not periode.is_closed:
        raise HTTPException(status_code=400, detail=ErrorMsg.PERIODE_DEJA_OUVERTE)

    later_closed = find_closed_later_periode(db, periode)
    if later_closed:
        raise HTTPException(
            status_code=400,
            detail=f"Impossible de réouvrir : la période « {later_closed.libelle} » est encore clôturée",
        )

    count = unlock_ecritures_periode(db, periode)

    periode.is_closed = False
    periode.closed_at = None
    periode.closed_by_id = None

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="PeriodeComptable",
        resource_id=str(periode_id),
        details=f"Réouverture période {periode.libelle} — motif: {body.motif} — {count} écriture(s) déverrouillée(s)",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(periode)
    return schemas.ApiResponse(
        data=PeriodeResponse.model_validate(periode),
        message=f"Période réouverte — {count} écriture(s) déverrouillée(s)",
    )


@router.get("/{periode_id}", response_model=schemas.ApiResponse[PeriodeResponse])
def get_periode(
    periode_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    periode = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.id == periode_id).first()
    if not periode:
        raise HTTPException(status_code=404, detail=ErrorMsg.PERIODE_INTROUVABLE)
    return schemas.ApiResponse(data=PeriodeResponse.model_validate(periode))
