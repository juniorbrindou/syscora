from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session, joinedload

import models
import schemas
import recurrence_service
from audit_service import get_client_ip, log_audit
from database import get_db
from messages import ErrorMsg, SuccessMsg
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/factures-recurrentes", tags=["Factures récurrentes"])

_require_read = PermissionChecker(Permission.FACTURES_READ)
_require_write = PermissionChecker(Permission.FACTURES_WRITE)
_require_delete = PermissionChecker(Permission.FACTURES_DELETE)


# ── Schemas ───────────────────────────────────────────────────────────────────

class LigneRecurrenteCreate(BaseModel):
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    taux_tva_id: int
    article_id: Optional[int] = None

    @field_validator("quantite", "prix_unitaire_ht", mode="before")
    @classmethod
    def round_val(cls, v) -> Decimal:
        return round(Decimal(str(v)), 4)


class LigneRecurrenteResponse(BaseModel):
    id: int
    article_id: Optional[int]
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    taux_tva_id: int

    model_config = {"from_attributes": True}


class FactureRecurrenteCreate(BaseModel):
    libelle: str
    tiers_id: int
    periodicite: models.PeriodiciteRecurrence
    jour_emission: int = 1
    date_debut: datetime
    date_fin: Optional[datetime] = None
    echeance_jours: int = 30
    notes: Optional[str] = None
    lignes: List[LigneRecurrenteCreate]


class FactureRecurrenteUpdate(BaseModel):
    libelle: Optional[str] = None
    tiers_id: Optional[int] = None
    periodicite: Optional[models.PeriodiciteRecurrence] = None
    jour_emission: Optional[int] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    echeance_jours: Optional[int] = None
    notes: Optional[str] = None
    lignes: Optional[List[LigneRecurrenteCreate]] = None


class FactureGenereeInfo(BaseModel):
    id: int
    numero: str
    statut: str
    date_facture: datetime
    total_ttc: Decimal

    model_config = {"from_attributes": True}


class FactureRecurrenteResponse(BaseModel):
    id: int
    libelle: str
    tiers_id: int
    periodicite: models.PeriodiciteRecurrence
    jour_emission: int
    date_debut: datetime
    date_fin: Optional[datetime]
    prochaine_emission: datetime
    echeance_jours: int
    notes: Optional[str]
    is_active: bool
    nb_factures_generees: int
    user_id: int
    created_at: datetime
    tiers: Optional[schemas.TiersResponse] = None
    lignes: List[LigneRecurrenteResponse] = []
    factures_generees: List[FactureGenereeInfo] = []

    model_config = {"from_attributes": True}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_modele_or_404(db: Session, modele_id: int) -> models.FactureRecurrente:
    modele = (
        db.query(models.FactureRecurrente)
        .options(
            joinedload(models.FactureRecurrente.tiers),
            joinedload(models.FactureRecurrente.lignes),
            joinedload(models.FactureRecurrente.factures_generees),
        )
        .filter(models.FactureRecurrente.id == modele_id)
        .first()
    )
    if not modele:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorMsg.FACTURE_RECURRENTE_INTROUVABLE,
        )
    return modele


def _validate_commun(db: Session, jour_emission: int, date_debut: datetime,
                     date_fin: Optional[datetime], lignes: Optional[List[LigneRecurrenteCreate]]) -> None:
    if not 1 <= jour_emission <= 28:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.JOUR_EMISSION_INVALIDE,
        )
    if date_fin is not None and date_fin <= date_debut:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.DATE_FIN_DOIT_ETRE_POSTERIEURE_A_DATE_DEBUT,
        )
    if lignes is not None:
        if not lignes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=ErrorMsg.AU_MOINS_UNE_LIGNE_RECURRENTE_REQUISE,
            )
        for ligne in lignes:
            if not db.query(models.TauxTVA).filter(models.TauxTVA.id == ligne.taux_tva_id).first():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=ErrorMsg.TAUX_TVA_INTROUVABLE_OU_INACTIF,
                )
            if ligne.article_id is not None:
                if not db.query(models.Article).filter(models.Article.id == ligne.article_id).first():
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=ErrorMsg.ARTICLE_INTROUVABLE,
                    )


def _replace_lignes(db: Session, modele: models.FactureRecurrente, lignes: List[LigneRecurrenteCreate]) -> None:
    for ligne in list(modele.lignes):
        db.delete(ligne)
    db.flush()
    for l in lignes:
        db.add(models.LigneFactureRecurrente(
            facture_recurrente_id=modele.id,
            article_id=l.article_id,
            designation=l.designation,
            quantite=l.quantite,
            prix_unitaire_ht=l.prix_unitaire_ht,
            taux_tva_id=l.taux_tva_id,
        ))


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=schemas.PaginatedResponse[FactureRecurrenteResponse])
def list_factures_recurrentes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    actif: bool = Query(None),
    tiers_id: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = (
        db.query(models.FactureRecurrente)
        .options(
            joinedload(models.FactureRecurrente.tiers),
            joinedload(models.FactureRecurrente.lignes),
        )
        .order_by(models.FactureRecurrente.prochaine_emission)
    )
    if actif is not None:
        q = q.filter(models.FactureRecurrente.is_active == actif)
    if tiers_id:
        q = q.filter(models.FactureRecurrente.tiers_id == tiers_id)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[FactureRecurrenteResponse](
        data=[FactureRecurrenteResponse.model_validate(m) for m in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.get("/{modele_id}", response_model=schemas.ApiResponse[FactureRecurrenteResponse])
def get_facture_recurrente(
    modele_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    modele = _get_modele_or_404(db, modele_id)
    return schemas.ApiResponse(data=FactureRecurrenteResponse.model_validate(modele))


@router.post("", response_model=schemas.ApiResponse[FactureRecurrenteResponse], status_code=status.HTTP_201_CREATED)
def create_facture_recurrente(
    data: FactureRecurrenteCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    tiers = db.query(models.Tiers).filter(
        models.Tiers.id == data.tiers_id, models.Tiers.is_active == True
    ).first()
    if not tiers:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.TIERS_INTROUVABLE)
    _validate_commun(db, data.jour_emission, data.date_debut, data.date_fin, data.lignes)

    modele = models.FactureRecurrente(
        libelle=data.libelle,
        tiers_id=data.tiers_id,
        periodicite=data.periodicite,
        jour_emission=data.jour_emission,
        date_debut=data.date_debut,
        date_fin=data.date_fin,
        prochaine_emission=recurrence_service.premiere_emission(
            data.date_debut, data.jour_emission, data.periodicite
        ),
        echeance_jours=data.echeance_jours,
        notes=data.notes,
        user_id=current_user.id,
    )
    try:
        db.add(modele)
        db.flush()
        for l in data.lignes:
            db.add(models.LigneFactureRecurrente(
                facture_recurrente_id=modele.id,
                article_id=l.article_id,
                designation=l.designation,
                quantite=l.quantite,
                prix_unitaire_ht=l.prix_unitaire_ht,
                taux_tva_id=l.taux_tva_id,
            ))
        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.CREATE,
            resource_type="FactureRecurrente",
            resource_id=str(modele.id),
            details=f"Création modèle récurrent « {modele.libelle} »",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    modele = _get_modele_or_404(db, modele.id)
    return schemas.ApiResponse(
        data=FactureRecurrenteResponse.model_validate(modele),
        message=SuccessMsg.FACTURE_RECURRENTE_CREEE,
    )


@router.put("/{modele_id}", response_model=schemas.ApiResponse[FactureRecurrenteResponse])
def update_facture_recurrente(
    modele_id: int,
    data: FactureRecurrenteUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    modele = _get_modele_or_404(db, modele_id)

    if data.tiers_id is not None:
        tiers = db.query(models.Tiers).filter(
            models.Tiers.id == data.tiers_id, models.Tiers.is_active == True
        ).first()
        if not tiers:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.TIERS_INTROUVABLE)

    jour = data.jour_emission if data.jour_emission is not None else modele.jour_emission
    date_debut = data.date_debut or modele.date_debut
    date_fin = data.date_fin if data.date_fin is not None else modele.date_fin
    _validate_commun(db, jour, date_debut, date_fin, data.lignes)

    updates = data.model_dump(exclude_none=True, exclude={"lignes"})
    for field, value in updates.items():
        setattr(modele, field, value)

    if data.jour_emission is not None or data.periodicite is not None or data.date_debut is not None:
        modele.prochaine_emission = recurrence_service.premiere_emission(
            modele.date_debut, modele.jour_emission, modele.periodicite
        )

    if data.lignes is not None:
        _replace_lignes(db, modele, data.lignes)

    db.commit()
    modele = _get_modele_or_404(db, modele_id)
    return schemas.ApiResponse(
        data=FactureRecurrenteResponse.model_validate(modele),
        message=SuccessMsg.FACTURE_RECURRENTE_MISE_A_JOUR,
    )


@router.post("/{modele_id}/toggle", response_model=schemas.ApiResponse[FactureRecurrenteResponse])
def toggle_facture_recurrente(
    modele_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    modele = _get_modele_or_404(db, modele_id)
    modele.is_active = not modele.is_active
    db.commit()
    db.refresh(modele)
    message = SuccessMsg.FACTURE_RECURRENTE_ACTIVEE if modele.is_active else SuccessMsg.FACTURE_RECURRENTE_EN_PAUSE
    return schemas.ApiResponse(
        data=FactureRecurrenteResponse.model_validate(modele),
        message=message,
    )


@router.delete("/{modele_id}", response_model=schemas.ApiResponse[None])
def delete_facture_recurrente(
    modele_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_delete),
):
    modele = _get_modele_or_404(db, modele_id)
    for facture in modele.factures_generees:
        facture.facture_recurrente_id = None
    db.delete(modele)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.FACTURE_RECURRENTE_SUPPRIMEE)


@router.post("/{modele_id}/generer", response_model=schemas.ApiResponse[FactureGenereeInfo])
def generer_maintenant(
    modele_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    modele = (
        db.query(models.FactureRecurrente)
        .options(
            joinedload(models.FactureRecurrente.lignes)
            .joinedload(models.LigneFactureRecurrente.taux_tva)
        )
        .filter(models.FactureRecurrente.id == modele_id)
        .first()
    )
    if not modele:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorMsg.FACTURE_RECURRENTE_INTROUVABLE,
        )
    if not modele.is_active:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.FACTURE_RECURRENTE_INACTIVE,
        )
    try:
        facture = recurrence_service.generer_pour_modele(db, modele)
        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.CREATE,
            resource_type="Facture",
            resource_id=str(facture.id),
            details=f"Génération manuelle depuis modèle récurrent {modele.id}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
        db.refresh(facture)
    except Exception:
        db.rollback()
        raise
    return schemas.ApiResponse(
        data=FactureGenereeInfo.model_validate(facture),
        message=SuccessMsg.FACTURE_GENEREE_DEPUIS_MODELE,
    )
