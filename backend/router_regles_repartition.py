"""API règles de répartition automatique (Epic 4)."""
from __future__ import annotations

from messages import ErrorMsg, SuccessMsg

import json
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session, joinedload

import models
import schemas
import repartition_auto_service as ras
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Répartition automatique"])


class RegleLigneCreate(BaseModel):
    axe_id: int
    section_id: Optional[int] = None
    pourcentage: Optional[Decimal] = None
    poids: Optional[Decimal] = None


class RegleCreate(BaseModel):
    libelle: str = Field(..., min_length=1, max_length=200)
    type_cle: models.TypeCleRepartition
    axe_cible_id: Optional[int] = None
    compte_prefix: Optional[str] = Field(default="6", max_length=20)
    is_active: bool = True
    lignes: List[RegleLigneCreate]

    @model_validator(mode="after")
    def lignes_non_vides(self) -> "RegleCreate":
        if not self.lignes:
            raise ValueError("Au moins une ligne requise")
        return self


class RegleUpdate(BaseModel):
    libelle: Optional[str] = Field(None, min_length=1, max_length=200)
    type_cle: Optional[models.TypeCleRepartition] = None
    axe_cible_id: Optional[int] = None
    compte_prefix: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None
    lignes: Optional[List[RegleLigneCreate]] = None


class PeriodeParams(BaseModel):
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None


class RegleLigneResponse(BaseModel):
    id: int
    axe_id: int
    section_id: Optional[int]
    pourcentage: Optional[Decimal]
    poids: Optional[Decimal]
    axe: Optional[schemas.AxeResponse] = None
    section: Optional[schemas.SectionResponse] = None

    model_config = {"from_attributes": True}


class RegleResponse(BaseModel):
    id: int
    libelle: str
    type_cle: models.TypeCleRepartition
    axe_cible_id: Optional[int]
    compte_prefix: Optional[str]
    is_active: bool
    lignes: List[RegleLigneResponse] = []

    model_config = {"from_attributes": True}


class SimulationResponse(BaseModel):
    nb_cibles: int
    nb_traitees: int
    nb_ignorees: int
    montant_total: Decimal
    previews: list[dict]
    warnings: list[str]


class ExecutionResponse(BaseModel):
    execution_id: int
    nb_cibles: int
    nb_traitees: int
    nb_ignorees: int
    montant_total: Decimal
    warnings: list[str]
    previews: list[dict]


def _regle_to_response(regle: models.RegleRepartition) -> RegleResponse:
    return RegleResponse.model_validate(regle)


def _validate_lignes_db(db: Session, data: RegleCreate | RegleUpdate, type_cle: models.TypeCleRepartition) -> None:
    lignes = data.lignes if isinstance(data, RegleCreate) else data.lignes
    if lignes is None:
        return
    for l in lignes:
        if not db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == l.axe_id).first():
            raise HTTPException(status_code=404, detail=f"Axe {l.axe_id} introuvable")
        if l.section_id and not db.query(models.SectionAnalytique).filter(
            models.SectionAnalytique.id == l.section_id,
            models.SectionAnalytique.axe_id == l.axe_id,
        ).first():
            raise HTTPException(status_code=404, detail=f"Section {l.section_id} invalide")


def _load_regle_query(db: Session):
    return (
        db.query(models.RegleRepartition)
        .options(
            joinedload(models.RegleRepartition.lignes).joinedload(models.RegleRepartitionLigne.axe),
            joinedload(models.RegleRepartition.lignes).joinedload(models.RegleRepartitionLigne.section),
        )
    )


@router.get("/regles-repartition", response_model=schemas.PaginatedResponse[RegleResponse])
def list_regles(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_READ)),
):
    q = _load_regle_query(db).order_by(models.RegleRepartition.libelle)
    if is_active is not None:
        q = q.filter(models.RegleRepartition.is_active == is_active)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[RegleResponse](
        data=[_regle_to_response(r) for r in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.get("/regles-repartition/{regle_id}", response_model=schemas.ApiResponse[RegleResponse])
def get_regle(
    regle_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_READ)),
):
    regle = _load_regle_query(db).filter(models.RegleRepartition.id == regle_id).first()
    if not regle:
        raise HTTPException(status_code=404, detail=ErrorMsg.REGLE_INTROUVABLE)
    return schemas.ApiResponse(data=_regle_to_response(regle))


@router.post("/regles-repartition", response_model=schemas.ApiResponse[RegleResponse], status_code=status.HTTP_201_CREATED)
def create_regle(
    data: RegleCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    _validate_lignes_db(db, data, data.type_cle)
    regle = models.RegleRepartition(
        libelle=data.libelle,
        type_cle=data.type_cle,
        axe_cible_id=data.axe_cible_id,
        compte_prefix=data.compte_prefix,
        is_active=data.is_active,
    )
    db.add(regle)
    db.flush()
    for l in data.lignes:
        db.add(
            models.RegleRepartitionLigne(
                regle_id=regle.id,
                axe_id=l.axe_id,
                section_id=l.section_id,
                pourcentage=l.pourcentage,
                poids=l.poids,
            )
        )
    db.flush()
    db.refresh(regle)
    temp = _load_regle_query(db).filter(models.RegleRepartition.id == regle.id).first()
    ras.validate_regle_lignes(temp)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="RegleRepartition",
        resource_id=str(regle.id),
        details=f"Règle créée : {regle.libelle}",
        ip_address=get_client_ip(request),
    )
    db.commit()
    regle = _load_regle_query(db).filter(models.RegleRepartition.id == regle.id).first()
    return schemas.ApiResponse(data=_regle_to_response(regle), message=SuccessMsg.REGLE_CREEE)


@router.put("/regles-repartition/{regle_id}", response_model=schemas.ApiResponse[RegleResponse])
def update_regle(
    regle_id: int,
    data: RegleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    regle = db.query(models.RegleRepartition).filter(models.RegleRepartition.id == regle_id).first()
    if not regle:
        raise HTTPException(status_code=404, detail=ErrorMsg.REGLE_INTROUVABLE)
    if data.lignes is not None:
        _validate_lignes_db(db, data, data.type_cle or regle.type_cle)
    for field, value in data.model_dump(exclude_none=True, exclude={"lignes"}).items():
        setattr(regle, field, value)
    if data.lignes is not None:
        db.query(models.RegleRepartitionLigne).filter(
            models.RegleRepartitionLigne.regle_id == regle.id
        ).delete()
        for l in data.lignes:
            db.add(
                models.RegleRepartitionLigne(
                    regle_id=regle.id,
                    axe_id=l.axe_id,
                    section_id=l.section_id,
                    pourcentage=l.pourcentage,
                    poids=l.poids,
                )
            )
    db.flush()
    temp = _load_regle_query(db).filter(models.RegleRepartition.id == regle.id).first()
    ras.validate_regle_lignes(temp)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="RegleRepartition",
        resource_id=str(regle.id),
        details=f"Règle mise à jour : {regle.libelle}",
        ip_address=get_client_ip(request),
    )
    db.commit()
    regle = _load_regle_query(db).filter(models.RegleRepartition.id == regle.id).first()
    return schemas.ApiResponse(data=_regle_to_response(regle), message=SuccessMsg.REGLE_MISE_A_JOUR)


@router.delete("/regles-repartition/{regle_id}", response_model=schemas.ApiResponse[None])
def delete_regle(
    regle_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    regle = db.query(models.RegleRepartition).filter(models.RegleRepartition.id == regle_id).first()
    if not regle:
        raise HTTPException(status_code=404, detail=ErrorMsg.REGLE_INTROUVABLE)
    libelle = regle.libelle
    db.delete(regle)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="RegleRepartition",
        resource_id=str(regle_id),
        details=f"Règle supprimée : {libelle}",
        ip_address=get_client_ip(request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.REGLE_SUPPRIMEE)


@router.post("/regles-repartition/{regle_id}/duplicate", response_model=schemas.ApiResponse[RegleResponse])
def duplicate_regle(
    regle_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    source = _load_regle_query(db).filter(models.RegleRepartition.id == regle_id).first()
    if not source:
        raise HTTPException(status_code=404, detail=ErrorMsg.REGLE_INTROUVABLE)
    copy = models.RegleRepartition(
        libelle=f"{source.libelle} (copie)",
        type_cle=source.type_cle,
        axe_cible_id=source.axe_cible_id,
        compte_prefix=source.compte_prefix,
        is_active=False,
    )
    db.add(copy)
    db.flush()
    for l in source.lignes:
        db.add(
            models.RegleRepartitionLigne(
                regle_id=copy.id,
                axe_id=l.axe_id,
                section_id=l.section_id,
                pourcentage=l.pourcentage,
                poids=l.poids,
            )
        )
    db.commit()
    copy = _load_regle_query(db).filter(models.RegleRepartition.id == copy.id).first()
    return schemas.ApiResponse(data=_regle_to_response(copy), message=SuccessMsg.REGLE_DUPLIQUEE)


@router.post("/regles-repartition/{regle_id}/simuler", response_model=schemas.ApiResponse[SimulationResponse])
def simuler_regle(
    regle_id: int,
    params: PeriodeParams,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    batch = ras.simulate(db, regle_id, date_debut=params.date_debut, date_fin=params.date_fin)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.EXPORT,
        resource_type="RegleRepartition",
        resource_id=str(regle_id),
        details=f"Simulation répartition — {batch.nb_traitees} écriture(s)",
        ip_address=get_client_ip(request),
    )
    db.commit()
    payload = SimulationResponse(
        nb_cibles=batch.nb_cibles,
        nb_traitees=batch.nb_traitees,
        nb_ignorees=batch.nb_ignorees,
        montant_total=batch.montant_total,
        previews=[p.to_dict() for p in batch.previews],
        warnings=batch.warnings,
    )
    return schemas.ApiResponse(data=payload, message=SuccessMsg.SIMULATION_TERMINEE)


@router.post("/regles-repartition/{regle_id}/executer", response_model=schemas.ApiResponse[ExecutionResponse])
def executer_regle(
    regle_id: int,
    params: PeriodeParams,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    execution, batch = ras.execute(
        db,
        regle_id,
        current_user.id,
        date_debut=params.date_debut,
        date_fin=params.date_fin,
    )
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="ExecutionRepartition",
        resource_id=str(execution.id),
        details=f"Exécution répartition règle {regle_id} — {batch.nb_traitees} écriture(s)",
        ip_address=get_client_ip(request),
    )
    db.commit()
    payload = ExecutionResponse(
        execution_id=execution.id,
        nb_cibles=batch.nb_cibles,
        nb_traitees=batch.nb_traitees,
        nb_ignorees=batch.nb_ignorees,
        montant_total=batch.montant_total,
        warnings=batch.warnings,
        previews=[p.to_dict() for p in batch.previews if not p.skipped],
    )
    return schemas.ApiResponse(data=payload, message=SuccessMsg.EXECUTION_TERMINEE)


@router.get("/regles-repartition/{regle_id}/executions", response_model=schemas.PaginatedResponse[dict])
def list_executions(
    regle_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_READ)),
):
    q = db.query(models.ExecutionRepartition).filter(models.ExecutionRepartition.regle_id == regle_id)
    total = q.count()
    items = q.order_by(models.ExecutionRepartition.executed_at.desc()).offset(skip).limit(limit).all()
    data = [
        {
            "id": e.id,
            "mode": e.mode.value,
            "nb_cibles": e.nb_cibles,
            "nb_traitees": e.nb_traitees,
            "nb_ignorees": e.nb_ignorees,
            "montant_total": float(e.montant_total),
            "executed_at": e.executed_at.isoformat(),
            "executed_by": e.executed_by,
        }
        for e in items
    ]
    return schemas.PaginatedResponse[dict](
        data=data,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.get("/executions-repartition/{execution_id}", response_model=schemas.ApiResponse[dict])
def get_execution(
    execution_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_READ)),
):
    execution = (
        db.query(models.ExecutionRepartition)
        .options(joinedload(models.ExecutionRepartition.lignes))
        .filter(models.ExecutionRepartition.id == execution_id)
        .first()
    )
    if not execution:
        raise HTTPException(status_code=404, detail=ErrorMsg.EXECUTION_INTROUVABLE)
    return schemas.ApiResponse(
        data={
            "id": execution.id,
            "regle_id": execution.regle_id,
            "mode": execution.mode.value,
            "nb_cibles": execution.nb_cibles,
            "nb_traitees": execution.nb_traitees,
            "nb_ignorees": execution.nb_ignorees,
            "montant_total": float(execution.montant_total),
            "executed_at": execution.executed_at.isoformat(),
            "warnings": json.loads(execution.warnings) if execution.warnings else [],
            "lignes": [
                {
                    "ecriture_source_id": l.ecriture_source_id,
                    "repartition_id": l.repartition_id,
                    "montant_source": float(l.montant_source),
                    "detail": json.loads(l.detail),
                }
                for l in execution.lignes
            ],
        }
    )
