"""Router relances clients — TICKET-127."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

import models
import schemas
from audit_service import get_client_ip
from database import get_db
from email_service import smtp_configured
from permissions import Permission, PermissionChecker
from relance_service import (
    NIVEAU_MAX, TEMPLATES_RELANCE, envoyer_relance, get_factures_a_relancer,
)

router = APIRouter(prefix="/relances", tags=["Relances clients"])

_require_read = PermissionChecker(Permission.FACTURES_READ)
_require_write = PermissionChecker(Permission.FACTURES_WRITE)


@router.get("/factures-en-retard", response_model=schemas.ApiResponse[list[schemas.FactureRetardInfo]])
def factures_en_retard(
    jours_retard: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    return schemas.ApiResponse(data=get_factures_a_relancer(db, jours_retard))


@router.get("/templates", response_model=schemas.ApiResponse[dict])
def templates_relance(
    _: models.User = Depends(_require_read),
):
    return schemas.ApiResponse(data={
        "templates": {str(n): t for n, t in TEMPLATES_RELANCE.items()},
        "niveau_max": NIVEAU_MAX,
        "smtp_configured": smtp_configured(),
    })


@router.get("", response_model=schemas.PaginatedResponse[schemas.RelanceClientRead])
def list_relances(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tiers_id: Optional[int] = Query(None),
    facture_id: Optional[int] = Query(None),
    statut: Optional[models.RelanceStatut] = Query(None),
    niveau: Optional[int] = Query(None, ge=1, le=NIVEAU_MAX),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = db.query(models.RelanceClient).order_by(models.RelanceClient.date_relance.desc())
    if tiers_id is not None:
        q = q.filter(models.RelanceClient.tiers_id == tiers_id)
    if facture_id is not None:
        q = q.filter(models.RelanceClient.facture_id == facture_id)
    if statut is not None:
        q = q.filter(models.RelanceClient.statut == statut)
    if niveau is not None:
        q = q.filter(models.RelanceClient.niveau == niveau)

    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.RelanceClientRead](
        data=[schemas.RelanceClientRead.model_validate(r) for r in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.RelanceClientRead], status_code=201)
def create_relance(
    data: schemas.RelanceClientCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    relance = envoyer_relance(
        db,
        facture_id=data.facture_id,
        niveau=data.niveau,
        email_destinataire=data.email_destinataire,
        objet=data.objet_email,
        corps=data.corps_email,
        current_user=current_user,
        ip_address=get_client_ip(http_request),
    )
    message = (
        f"Relance niveau {relance.niveau} envoyée"
        if relance.statut == models.RelanceStatut.ENVOYEE
        else f"Relance niveau {relance.niveau} en échec d'envoi (tracée)"
    )
    return schemas.ApiResponse(
        data=schemas.RelanceClientRead.model_validate(relance),
        message=message,
    )


@router.get("/tiers/{tiers_id}", response_model=schemas.ApiResponse[list[schemas.RelanceClientRead]])
def historique_relances_tiers(
    tiers_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    relances = (
        db.query(models.RelanceClient)
        .filter(models.RelanceClient.tiers_id == tiers_id)
        .order_by(models.RelanceClient.date_relance.desc())
        .all()
    )
    return schemas.ApiResponse(data=[schemas.RelanceClientRead.model_validate(r) for r in relances])
