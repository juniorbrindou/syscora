"""Router avoirs (crédit notes) — TICKET-126."""
from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from services.reference_service import prochaine_reference
import models
from devise_service import arrondir
from services.gl_posting import contrepasser
from services.solde_service import actualiser_statut, total_avoirs
import schemas
from audit_service import get_client_ip, log_audit
from database import get_db
from facturation_comptable import generer_ecriture_avoir
from pdf_service import generate_avoir_pdf, get_societe_config
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/avoirs", tags=["Avoirs"])

_require_read = PermissionChecker(Permission.FACTURES_READ)
_require_write = PermissionChecker(Permission.FACTURES_WRITE)

STATUTS_FACTURE_ELIGIBLES = ("EMISE", "PAYEE")


def _generate_numero_avoir(db: Session, date_avoir=None) -> str:
    ref_date = date_avoir if date_avoir else datetime.now(timezone.utc)
    date_str = ref_date.strftime("%Y%m%d")
    return prochaine_reference(db, models.Avoir.numero_avoir, f"AV-{date_str}", 5)


def _totaux_lignes(lignes: list[schemas.LigneAvoirCreate]) -> tuple[Decimal, Decimal, Decimal]:
    ht = sum((l.montant_ht for l in lignes), Decimal("0"))
    tva = sum((l.montant_tva for l in lignes), Decimal("0"))
    ttc = sum((l.montant_ttc for l in lignes), Decimal("0"))
    return ht, tva, ttc


def _arrondir_lignes(db: Session, lignes) -> None:
    """Montants des lignes ramenés aux décimales de la devise."""
    for l in lignes:
        l.montant_ht = arrondir(db, l.montant_ht)
        l.montant_tva = arrondir(db, l.montant_tva)
        l.montant_ttc = l.montant_ht + l.montant_tva


def _assert_plafond_facture(montant_ttc: Decimal, facture: models.Facture) -> None:
    if montant_ttc > facture.total_ttc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Le montant TTC de l'avoir ({montant_ttc}) dépasse le TTC "
                f"de la facture d'origine ({facture.total_ttc})"
            ),
        )


def _get_avoir(db: Session, avoir_id: int) -> models.Avoir:
    avoir = (
        db.query(models.Avoir)
        .options(
            joinedload(models.Avoir.lignes).joinedload(models.LigneAvoir.taux_tva),
            joinedload(models.Avoir.tiers),
            joinedload(models.Avoir.facture_origine),
        )
        .filter(models.Avoir.id == avoir_id)
        .first()
    )
    if not avoir:
        raise HTTPException(status_code=404, detail=ErrorMsg.AVOIR_INTROUVABLE)
    return avoir


@router.get("", response_model=schemas.PaginatedResponse[schemas.AvoirRead])
def list_avoirs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tiers_id: Optional[int] = Query(None),
    statut: Optional[models.AvoirStatut] = Query(None),
    date_debut: Optional[datetime] = Query(None),
    date_fin: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = (
        db.query(models.Avoir)
        .options(joinedload(models.Avoir.lignes))
        .order_by(models.Avoir.date_avoir.desc())
    )
    if tiers_id is not None:
        q = q.filter(models.Avoir.tiers_id == tiers_id)
    if statut is not None:
        q = q.filter(models.Avoir.statut == statut)
    if date_debut is not None:
        q = q.filter(models.Avoir.date_avoir >= date_debut)
    if date_fin is not None:
        q = q.filter(models.Avoir.date_avoir <= date_fin)

    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.AvoirRead](
        data=[schemas.AvoirRead.model_validate(a) for a in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.AvoirRead], status_code=status.HTTP_201_CREATED)
def create_avoir(
    data: schemas.AvoirCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    facture = db.query(models.Facture).filter(models.Facture.id == data.facture_origine_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_D_ORIGINE_INTROUVABLE)
    if facture.statut not in STATUTS_FACTURE_ELIGIBLES:
        raise HTTPException(
            status_code=400,
            detail=f"Un avoir ne peut être créé que sur une facture EMISE ou PAYEE (statut actuel : {facture.statut})",
        )
    if not data.lignes:
        raise HTTPException(status_code=422, detail=ErrorMsg.UN_AVOIR_DOIT_CONTENIR_AU_MOINS_UNE_LIGNE)

    _arrondir_lignes(db, data.lignes)

    ht, tva, ttc = _totaux_lignes(data.lignes)
    _assert_plafond_facture(ttc, facture)

    avoir = models.Avoir(
        numero_avoir=_generate_numero_avoir(db, data.date_avoir),
        facture_origine_id=facture.id,
        tiers_id=facture.tiers_id,
        date_avoir=data.date_avoir,
        motif=data.motif,
        montant_ht=ht,
        montant_tva=tva,
        montant_ttc=ttc,
        statut=models.AvoirStatut.BROUILLON,
        created_by_id=current_user.id,
    )
    db.add(avoir)
    db.flush()

    for ligne in data.lignes:
        db.add(models.LigneAvoir(avoir_id=avoir.id, **ligne.model_dump()))

    db.commit()
    db.refresh(avoir)
    return schemas.ApiResponse[schemas.AvoirRead](
        data=schemas.AvoirRead.model_validate(avoir),
        message=SuccessMsg.AVOIR_CREE_EN_BROUILLON,
    )


@router.get("/facture/{facture_id}", response_model=schemas.ApiResponse[list[schemas.AvoirRead]])
def list_avoirs_facture(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    avoirs = (
        db.query(models.Avoir)
        .options(joinedload(models.Avoir.lignes))
        .filter(models.Avoir.facture_origine_id == facture_id)
        .order_by(models.Avoir.date_avoir.desc())
        .all()
    )
    return schemas.ApiResponse(data=[schemas.AvoirRead.model_validate(a) for a in avoirs])


@router.get("/{avoir_id}", response_model=schemas.ApiResponse[schemas.AvoirRead])
def get_avoir(
    avoir_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    avoir = _get_avoir(db, avoir_id)
    return schemas.ApiResponse(data=schemas.AvoirRead.model_validate(avoir))


@router.put("/{avoir_id}", response_model=schemas.ApiResponse[schemas.AvoirRead])
def update_avoir(
    avoir_id: int,
    data: schemas.AvoirUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    avoir = _get_avoir(db, avoir_id)
    if avoir.statut != models.AvoirStatut.BROUILLON:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEUL_UN_AVOIR_BROUILLON_PEUT_ETRE_MODIFIE)

    if data.date_avoir is not None:
        avoir.date_avoir = data.date_avoir
    if data.motif is not None:
        avoir.motif = data.motif
    if data.lignes is not None:
        if not data.lignes:
            raise HTTPException(status_code=422, detail=ErrorMsg.UN_AVOIR_DOIT_CONTENIR_AU_MOINS_UNE_LIGNE)
        _arrondir_lignes(db, data.lignes)
        ht, tva, ttc = _totaux_lignes(data.lignes)
        _assert_plafond_facture(ttc, avoir.facture_origine)
        for ligne in list(avoir.lignes):
            db.delete(ligne)
        db.flush()
        for ligne in data.lignes:
            db.add(models.LigneAvoir(avoir_id=avoir.id, **ligne.model_dump()))
        avoir.montant_ht, avoir.montant_tva, avoir.montant_ttc = ht, tva, ttc

    db.commit()
    db.refresh(avoir)
    return schemas.ApiResponse(
        data=schemas.AvoirRead.model_validate(avoir),
        message=SuccessMsg.AVOIR_MIS_A_JOUR,
    )


@router.delete("/{avoir_id}", response_model=schemas.ApiResponse[dict])
def delete_avoir(
    avoir_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    avoir = _get_avoir(db, avoir_id)
    if avoir.statut != models.AvoirStatut.BROUILLON:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEUL_UN_AVOIR_BROUILLON_PEUT_ETRE_SUPPRIME)
    db.delete(avoir)
    db.commit()
    return schemas.ApiResponse(data={"id": avoir_id}, message=SuccessMsg.AVOIR_SUPPRIME)


@router.post("/{avoir_id}/emettre", response_model=schemas.ApiResponse[schemas.AvoirRead])
def emettre_avoir(
    avoir_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    avoir = _get_avoir(db, avoir_id)
    if avoir.statut != models.AvoirStatut.BROUILLON:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEUL_UN_AVOIR_BROUILLON_PEUT_ETRE_EMIS)
    if avoir.montant_ttc <= 0:
        raise HTTPException(status_code=422, detail=ErrorMsg.LE_MONTANT_TTC_DE_L_AVOIR_DOIT_ETRE)
    for ligne in avoir.lignes:
        if ligne.montant_ht <= 0:
            raise HTTPException(
                status_code=422,
                detail=f"La ligne « {ligne.designation} » a un montant HT non positif",
            )
    # verrou de ligne : deux émissions simultanées ne peuvent pas dépasser ensemble le montant de la facture
    db.query(models.Facture.id).filter(models.Facture.id == avoir.facture_origine_id).with_for_update().first()
    deja = total_avoirs(db, avoir.facture_origine_id, sauf_avoir_id=avoir.id)
    if deja + avoir.montant_ttc > avoir.facture_origine.total_ttc:
        raise HTTPException(
            status_code=422,
            detail=(f"Le total des avoirs dépasse le TTC de la facture ({avoir.facture_origine.total_ttc}) : "
                    f"{deja} déjà émis, {avoir.montant_ttc} demandé."),
        )

    generer_ecriture_avoir(db, avoir, avoir.facture_origine, current_user)
    avoir.statut = models.AvoirStatut.EMIS
    actualiser_statut(db, avoir.facture_origine)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="avoir",
        resource_id=str(avoir.id),
        details=f"Émission avoir {avoir.numero_avoir} sur facture {avoir.facture_origine.numero}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(avoir)
    return schemas.ApiResponse(
        data=schemas.AvoirRead.model_validate(avoir),
        message=f"Avoir {avoir.numero_avoir} émis",
    )


@router.post("/{avoir_id}/annuler", response_model=schemas.ApiResponse[schemas.AvoirRead])
def annuler_avoir(
    avoir_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    avoir = _get_avoir(db, avoir_id)
    if avoir.statut != models.AvoirStatut.EMIS:
        raise HTTPException(status_code=400, detail=ErrorMsg.SEUL_UN_AVOIR_EMIS_PEUT_ETRE_ANNULE)

    contrepasser(db, avoir.ecriture_gl_id, current_user)

    avoir.statut = models.AvoirStatut.ANNULE
    actualiser_statut(db, avoir.facture_origine)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="avoir",
        resource_id=str(avoir.id),
        details=f"Annulation avoir {avoir.numero_avoir}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(avoir)
    return schemas.ApiResponse(
        data=schemas.AvoirRead.model_validate(avoir),
        message=f"Avoir {avoir.numero_avoir} annulé",
    )


@router.get(
    "/{avoir_id}/pdf",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {}}, "description": "Document PDF de l'avoir"},
        400: {"description": "Avoir non éligible (brouillon)"},
        404: {"description": "Avoir introuvable"},
    },
    summary="Exporter un avoir en PDF",
)
def pdf_avoir(
    avoir_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    avoir = _get_avoir(db, avoir_id)
    if avoir.statut == models.AvoirStatut.BROUILLON:
        raise HTTPException(status_code=400, detail=ErrorMsg.UN_AVOIR_BROUILLON_NE_PEUT_PAS_ETRE_EXPORTE)

    slug = getattr(request.state, "tenant_slug", None) or "default"
    pdf_bytes = generate_avoir_pdf(avoir, get_societe_config(db, slug))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{avoir.numero_avoir}.pdf"'},
    )
