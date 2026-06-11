from messages import ErrorMsg, SuccessMsg
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, field_validator, model_validator
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Analytique Avancée"])


# ── Sections analytiques ──────────────────────────────────────────────────────

@router.get("/sections", response_model=schemas.PaginatedResponse[schemas.SectionResponse])
def list_sections(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    axe_id: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.SectionAnalytique).order_by(models.SectionAnalytique.code)
    if axe_id:
        q = q.filter(models.SectionAnalytique.axe_id == axe_id)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.SectionResponse](
        data=[schemas.SectionResponse.model_validate(s) for s in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/sections", response_model=schemas.ApiResponse[schemas.SectionResponse], status_code=status.HTTP_201_CREATED)
def create_section(
    data: schemas.SectionCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    if db.query(models.SectionAnalytique).filter(models.SectionAnalytique.code == data.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_SECTION_EXISTE_DEJA)
    if not db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == data.axe_id).first():
        raise HTTPException(status_code=404, detail=ErrorMsg.AXE_ANALYTIQUE_INTROUVABLE)
    section = models.SectionAnalytique(**data.model_dump())
    db.add(section)
    db.commit()
    db.refresh(section)
    return schemas.ApiResponse(data=schemas.SectionResponse.model_validate(section), message=SuccessMsg.SECTION_CREEE)


@router.put("/sections/{section_id}", response_model=schemas.ApiResponse[schemas.SectionResponse])
def update_section(
    section_id: int,
    data: schemas.SectionUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    section = db.query(models.SectionAnalytique).filter(models.SectionAnalytique.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail=ErrorMsg.SECTION_INTROUVABLE)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(section, field, value)
    db.commit()
    db.refresh(section)
    return schemas.ApiResponse(data=schemas.SectionResponse.model_validate(section), message=SuccessMsg.SECTION_MISE_A_JOUR)


@router.delete("/sections/{section_id}", response_model=schemas.ApiResponse[None])
def delete_section(
    section_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    section = db.query(models.SectionAnalytique).filter(models.SectionAnalytique.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail=ErrorMsg.SECTION_INTROUVABLE)
    db.delete(section)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.SECTION_SUPPRIMEE)


# ── Répartitions analytiques ──────────────────────────────────────────────────

class RepartitionLigneCreate(BaseModel):
    axe_id: int
    section_id: Optional[int] = None
    pourcentage: Decimal

    @field_validator("pourcentage", mode="before")
    @classmethod
    def check_pct(cls, v) -> Decimal:
        v = round(Decimal(str(v)), 2)
        if v <= 0 or v > 100:
            raise ValueError("Le pourcentage doit être entre 0.01 et 100")
        return v


class RepartitionCreate(BaseModel):
    ecriture_id: int
    lignes: List[RepartitionLigneCreate]

    @model_validator(mode="after")
    def total_100(self) -> "RepartitionCreate":
        total = sum(l.pourcentage for l in self.lignes)
        if abs(total - 100) > Decimal("0.01"):
            raise ValueError(f"La somme des pourcentages doit être 100% (actuel: {total}%)")
        return self


class RepartitionLigneResponse(BaseModel):
    id: int
    axe_id: int
    section_id: Optional[int]
    pourcentage: Decimal
    montant_reparti: Decimal
    axe: Optional[schemas.AxeResponse] = None
    section: Optional[schemas.SectionResponse] = None

    model_config = {"from_attributes": True}


class RepartitionResponse(BaseModel):
    id: int
    ecriture_id: int
    lignes: List[RepartitionLigneResponse] = []

    model_config = {"from_attributes": True}


@router.post("/repartitions", response_model=schemas.ApiResponse[RepartitionResponse], status_code=status.HTTP_201_CREATED)
def create_repartition(
    data: RepartitionCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    ecriture = db.query(models.EcritureAnalytique).filter(models.EcritureAnalytique.id == data.ecriture_id).first()
    if not ecriture:
        raise HTTPException(status_code=404, detail=ErrorMsg.ECRITURE_ANALYTIQUE_INTROUVABLE)

    if db.query(models.RepartitionAnalytique).filter(models.RepartitionAnalytique.ecriture_id == data.ecriture_id).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.UNE_REPARTITION_EXISTE_DEJA_POUR_CETTE_ECRITURE)

    for l in data.lignes:
        if not db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == l.axe_id).first():
            raise HTTPException(status_code=404, detail=f"Axe {l.axe_id} introuvable")
        if l.section_id and not db.query(models.SectionAnalytique).filter(
            models.SectionAnalytique.id == l.section_id,
            models.SectionAnalytique.axe_id == l.axe_id
        ).first():
            raise HTTPException(status_code=404, detail=f"Section {l.section_id} introuvable ou n'appartient pas à l'axe {l.axe_id}")

    repartition = models.RepartitionAnalytique(ecriture_id=data.ecriture_id)
    db.add(repartition)
    db.flush()

    for l in data.lignes:
        montant_reparti = round(Decimal(str(ecriture.montant)) * l.pourcentage / 100, 2)
        ligne = models.RepartitionLigne(
            repartition_id=repartition.id,
            axe_id=l.axe_id,
            section_id=l.section_id,
            pourcentage=l.pourcentage,
            montant_reparti=montant_reparti,
        )
        db.add(ligne)

    db.commit()
    db.refresh(repartition)

    result = (
        db.query(models.RepartitionAnalytique)
        .options(
            joinedload(models.RepartitionAnalytique.lignes).joinedload(models.RepartitionLigne.axe),
            joinedload(models.RepartitionAnalytique.lignes).joinedload(models.RepartitionLigne.section),
        )
        .filter(models.RepartitionAnalytique.id == repartition.id)
        .first()
    )
    return schemas.ApiResponse(data=RepartitionResponse.model_validate(result), message=SuccessMsg.REPARTITION_ANALYTIQUE_CREEE)


@router.get("/repartitions/{ecriture_id}", response_model=schemas.ApiResponse[RepartitionResponse])
def get_repartition(
    ecriture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    repartition = (
        db.query(models.RepartitionAnalytique)
        .options(
            joinedload(models.RepartitionAnalytique.lignes).joinedload(models.RepartitionLigne.axe),
            joinedload(models.RepartitionAnalytique.lignes).joinedload(models.RepartitionLigne.section),
        )
        .filter(models.RepartitionAnalytique.ecriture_id == ecriture_id)
        .first()
    )
    if not repartition:
        raise HTTPException(status_code=404, detail=ErrorMsg.AUCUNE_REPARTITION_POUR_CETTE_ECRITURE)
    return schemas.ApiResponse(data=RepartitionResponse.model_validate(repartition))


@router.delete("/repartitions/{repartition_id}", response_model=schemas.ApiResponse[None])
def delete_repartition(
    repartition_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.ANALYTIQUE_WRITE)),
):
    repartition = db.query(models.RepartitionAnalytique).filter(models.RepartitionAnalytique.id == repartition_id).first()
    if not repartition:
        raise HTTPException(status_code=404, detail=ErrorMsg.REPARTITION_INTROUVABLE)
    db.delete(repartition)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.REPARTITION_SUPPRIMEE)
