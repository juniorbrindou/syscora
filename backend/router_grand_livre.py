from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from facturation_comptable import trouver_facture_par_ecriture
from gl_validation import assert_lignes_plan_actif
from periode_service import assert_date_ecriture_autorisee
from plan_compte_service import get_active_plan
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Grand Livre"])


# ── Journaux ──────────────────────────────────────────────────────────────────

@router.get("/journaux", response_model=schemas.ApiResponse[list[schemas.JournalResponse]])
def list_journaux(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    journaux = db.query(models.Journal).filter(models.Journal.is_active == True).order_by(models.Journal.code).all()
    return schemas.ApiResponse(data=[schemas.JournalResponse.model_validate(j) for j in journaux])


@router.post("/journaux", response_model=schemas.ApiResponse[schemas.JournalResponse], status_code=status.HTTP_201_CREATED)
def create_journal(
    data: schemas.JournalCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    if db.query(models.Journal).filter(models.Journal.code == data.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_JOURNAL_EXISTE_DEJA)
    journal = models.Journal(**data.model_dump())
    db.add(journal)
    db.commit()
    db.refresh(journal)
    return schemas.ApiResponse(data=schemas.JournalResponse.model_validate(journal), message=SuccessMsg.JOURNAL_CREE)


# ── Écritures Grand Livre ─────────────────────────────────────────────────────

def _next_reference(db: Session, journal_code: str, date: datetime) -> str:
    prefix = f"GL-{journal_code}-{date.strftime('%Y%m%d')}"
    count = db.query(models.EcritureGrandLivre).filter(
        models.EcritureGrandLivre.reference.like(f"{prefix}-%")
    ).count()
    return f"{prefix}-{count + 1:04d}"


@router.get("/grand-livre", response_model=schemas.PaginatedResponse[schemas.EcritureGLResponse])
def list_ecritures_gl(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    journal_id: int = Query(None),
    date_debut: datetime = Query(None),
    date_fin: datetime = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = (
        db.query(models.EcritureGrandLivre)
        .options(
            joinedload(models.EcritureGrandLivre.journal),
            joinedload(models.EcritureGrandLivre.lignes).joinedload(models.LigneEcriture.compte),
        )
        .order_by(models.EcritureGrandLivre.date_ecriture.desc())
    )
    if journal_id:
        q = q.filter(models.EcritureGrandLivre.journal_id == journal_id)
    if date_debut:
        q = q.filter(models.EcritureGrandLivre.date_ecriture >= date_debut)
    if date_fin:
        q = q.filter(models.EcritureGrandLivre.date_ecriture <= date_fin)

    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.EcritureGLResponse](
        data=[schemas.EcritureGLResponse.model_validate(e) for e in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/grand-livre", response_model=schemas.ApiResponse[schemas.EcritureGLResponse], status_code=status.HTTP_201_CREATED)
def create_ecriture_gl(
    data: schemas.EcritureGLCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    journal = db.query(models.Journal).filter(models.Journal.id == data.journal_id, models.Journal.is_active == True).first()
    if not journal:
        raise HTTPException(status_code=404, detail=ErrorMsg.JOURNAL_INTROUVABLE_OU_INACTIF)

    assert_date_ecriture_autorisee(db, data.date_ecriture)
    active_plan = get_active_plan(db)
    assert_lignes_plan_actif(db, [ligne.compte_id for ligne in data.lignes], active_plan)

    for ligne in data.lignes:
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == ligne.compte_id, models.CompteGeneral.is_active == True).first():
            raise HTTPException(status_code=404, detail=f"Compte général {ligne.compte_id} introuvable ou inactif")

    reference = _next_reference(db, journal.code, data.date_ecriture)
    ecriture = models.EcritureGrandLivre(
        reference=reference,
        date_ecriture=data.date_ecriture,
        libelle=data.libelle,
        journal_id=data.journal_id,
        user_id=current_user.id,
    )
    db.add(ecriture)
    db.flush()

    for l in data.lignes:
        ligne = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=l.compte_id,
            libelle=l.libelle,
            debit=l.debit,
            credit=l.credit,
        )
        db.add(ligne)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="EcritureGrandLivre",
        resource_id=str(ecriture.id),
        details=f"Création écriture {reference}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(ecriture)

    result = (
        db.query(models.EcritureGrandLivre)
        .options(
            joinedload(models.EcritureGrandLivre.journal),
            joinedload(models.EcritureGrandLivre.lignes).joinedload(models.LigneEcriture.compte),
        )
        .filter(models.EcritureGrandLivre.id == ecriture.id)
        .first()
    )
    return schemas.ApiResponse(
        data=schemas.EcritureGLResponse.model_validate(result),
        message=SuccessMsg.ECRITURE_COMPTABLE_CREEE_AVEC_SUCCES,
    )


@router.get("/grand-livre/{ecriture_id}", response_model=schemas.ApiResponse[schemas.EcritureGLResponse])
def get_ecriture_gl(
    ecriture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    ecriture = (
        db.query(models.EcritureGrandLivre)
        .options(
            joinedload(models.EcritureGrandLivre.journal),
            joinedload(models.EcritureGrandLivre.lignes).joinedload(models.LigneEcriture.compte),
        )
        .filter(models.EcritureGrandLivre.id == ecriture_id)
        .first()
    )
    if not ecriture:
        raise HTTPException(status_code=404, detail=ErrorMsg.ECRITURE_INTROUVABLE)
    data = schemas.EcritureGLResponse.model_validate(ecriture)
    data.facture_id = trouver_facture_par_ecriture(db, ecriture_id)
    return schemas.ApiResponse(data=data)


@router.delete("/grand-livre/{ecriture_id}", response_model=schemas.ApiResponse[None])
def delete_ecriture_gl(
    ecriture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    ecriture = db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.id == ecriture_id).first()
    if not ecriture:
        raise HTTPException(status_code=404, detail=ErrorMsg.ECRITURE_INTROUVABLE)
    if ecriture.is_locked:
        raise HTTPException(status_code=400, detail=ErrorMsg.CETTE_ECRITURE_EST_VERROUILLEE_PERIODE_CLOTUREE)
    ref = ecriture.reference
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="EcritureGrandLivre",
        resource_id=str(ecriture_id),
        details=f"Suppression écriture {ref}",
        ip_address=get_client_ip(http_request),
    )
    db.delete(ecriture)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.ECRITURE_SUPPRIMEE)


@router.patch("/grand-livre/{ecriture_id}/lock", response_model=schemas.ApiResponse[None])
def lock_ecriture_gl(
    ecriture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    ecriture = db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.id == ecriture_id).first()
    if not ecriture:
        raise HTTPException(status_code=404, detail=ErrorMsg.ECRITURE_INTROUVABLE)
    ecriture.is_locked = True
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="EcritureGrandLivre",
        resource_id=str(ecriture_id),
        details=f"Verrouillage écriture {ecriture.reference}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.ECRITURE_VERROUILLEE)
