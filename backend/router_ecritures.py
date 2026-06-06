from datetime import timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user
from database import get_db

router = APIRouter(prefix="/ecritures", tags=["Écritures analytiques"])


def _generate_reference(db: Session, date_ecriture=None) -> str:
    from datetime import datetime
    ref_date = date_ecriture if date_ecriture else datetime.now(timezone.utc)
    date_str = ref_date.strftime("%Y%m%d")
    count = db.query(models.EcritureAnalytique).filter(
        models.EcritureAnalytique.reference.like(f"ECR-{date_str}-%")
    ).count()
    return f"ECR-{date_str}-{count + 1:05d}"


@router.get("", response_model=schemas.PaginatedResponse[schemas.EcritureResponse])
def list_ecritures(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    compte_id: Optional[int] = None,
    axe_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = (
        db.query(models.EcritureAnalytique)
        .options(
            joinedload(models.EcritureAnalytique.compte),
            joinedload(models.EcritureAnalytique.axe),
        )
        .order_by(models.EcritureAnalytique.date_ecriture.desc())
    )
    if compte_id is not None:
        q = q.filter(models.EcritureAnalytique.compte_id == compte_id)
    if axe_id is not None:
        q = q.filter(models.EcritureAnalytique.axe_id == axe_id)

    total = q.count()
    items = q.offset(skip).limit(limit).all()

    exec_map: dict[int, int] = {}
    if items:
        ecriture_ids = [e.id for e in items]
        rows = (
            db.query(
                models.ExecutionRepartitionLigne.ecriture_source_id,
                models.ExecutionRepartitionLigne.execution_id,
            )
            .filter(models.ExecutionRepartitionLigne.ecriture_source_id.in_(ecriture_ids))
            .all()
        )
        exec_map = {src_id: exec_id for src_id, exec_id in rows}

    responses = []
    for e in items:
        resp = schemas.EcritureResponse.model_validate(e)
        exec_id = exec_map.get(e.id)
        if exec_id is not None:
            resp = resp.model_copy(update={"repartition_auto_execution_id": exec_id})
        responses.append(resp)

    return schemas.PaginatedResponse[schemas.EcritureResponse](
        data=responses,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.EcritureResponse], status_code=201)
def create_ecriture(
    ecriture: schemas.EcritureCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Validate compte and axe exist and are active
    compte = db.query(models.CompteAnalytique).filter(
        models.CompteAnalytique.id == ecriture.compte_id,
        models.CompteAnalytique.is_active == True,
    ).first()
    if not compte:
        raise HTTPException(status_code=400, detail="Compte analytique introuvable ou inactif")

    axe = db.query(models.AxeAnalytique).filter(
        models.AxeAnalytique.id == ecriture.axe_id,
        models.AxeAnalytique.is_active == True,
    ).first()
    if not axe:
        raise HTTPException(status_code=400, detail="Axe analytique introuvable ou inactif")

    db_ecriture = models.EcritureAnalytique(
        reference=_generate_reference(db, ecriture.date_ecriture),
        date_ecriture=ecriture.date_ecriture,
        libelle=ecriture.libelle,
        montant=ecriture.montant,
        sens=ecriture.sens,
        devise=ecriture.devise,
        compte_id=ecriture.compte_id,
        axe_id=ecriture.axe_id,
        user_id=current_user.id,
    )
    db.add(db_ecriture)
    db.commit()
    db.refresh(db_ecriture)
    # Trigger relationship loads
    db_ecriture.compte
    db_ecriture.axe

    return schemas.ApiResponse[schemas.EcritureResponse](
        data=schemas.EcritureResponse.model_validate(db_ecriture),
        message="Écriture analytique enregistrée avec succès",
    )


@router.get("/{ecriture_id}", response_model=schemas.ApiResponse[schemas.EcritureResponse])
def get_ecriture(
    ecriture_id: int,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    ecriture = (
        db.query(models.EcritureAnalytique)
        .options(
            joinedload(models.EcritureAnalytique.compte),
            joinedload(models.EcritureAnalytique.axe),
        )
        .filter(models.EcritureAnalytique.id == ecriture_id)
        .first()
    )
    if not ecriture:
        raise HTTPException(status_code=404, detail="Écriture introuvable")
    return schemas.ApiResponse[schemas.EcritureResponse](
        data=schemas.EcritureResponse.model_validate(ecriture),
    )
