from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session, joinedload

from services.reference_service import prochaine_reference
import models
from devise_service import arrondir
import schemas
from audit_service import get_client_ip, log_audit
from database import get_db
from messages import ErrorMsg, SuccessMsg
from pdf_service import generate_devis_pdf, get_societe_config
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/devis", tags=["Devis"])

_require_read = PermissionChecker(Permission.DEVIS_READ)
_require_write = PermissionChecker(Permission.DEVIS_WRITE)
_require_delete = PermissionChecker(Permission.DEVIS_DELETE)


# ── Schemas ───────────────────────────────────────────────────────────────────

class LigneDevisCreate(BaseModel):
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    taux_tva_id: int
    article_id: Optional[int] = None

    @field_validator("quantite", "prix_unitaire_ht", mode="before")
    @classmethod
    def round_val(cls, v) -> Decimal:
        return round(Decimal(str(v)), 4)


class LigneDevisResponse(BaseModel):
    id: int
    article_id: Optional[int]
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    taux_tva_id: int

    model_config = {"from_attributes": True}


class DevisCreate(BaseModel):
    tiers_id: int
    date_devis: datetime
    date_validite: datetime
    notes: Optional[str] = None
    lignes: List[LigneDevisCreate]


class DevisUpdate(BaseModel):
    tiers_id: Optional[int] = None
    date_devis: Optional[datetime] = None
    date_validite: Optional[datetime] = None
    notes: Optional[str] = None
    lignes: Optional[List[LigneDevisCreate]] = None


class DevisResponse(BaseModel):
    id: int
    numero: str
    statut: models.DevisStatut
    tiers_id: int
    date_devis: datetime
    date_validite: datetime
    notes: Optional[str]
    total_ht: Decimal
    total_tva: Decimal
    total_ttc: Decimal
    facture_id: Optional[int]
    user_id: int
    created_at: datetime
    tiers: Optional[schemas.TiersResponse] = None
    lignes: List[LigneDevisResponse] = []

    model_config = {"from_attributes": True}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _next_numero(db: Session, date: datetime) -> str:
    day = date.strftime("%Y%m%d")
    return prochaine_reference(db, models.Devis.numero, f"DEV-{day}", 5)


def _est_expire(devis: models.Devis) -> bool:
    if devis.statut != models.DevisStatut.ENVOYE:
        return False
    validite = devis.date_validite
    now = datetime.now(timezone.utc)
    if validite.tzinfo is None:
        now = now.replace(tzinfo=None)
    return validite < now


def _statut_effectif(devis: models.Devis) -> models.DevisStatut:
    return models.DevisStatut.EXPIRE if _est_expire(devis) else devis.statut


def _to_response(devis: models.Devis) -> DevisResponse:
    resp = DevisResponse.model_validate(devis)
    resp.statut = _statut_effectif(devis)
    return resp


def _get_devis_or_404(db: Session, devis_id: int) -> models.Devis:
    devis = (
        db.query(models.Devis)
        .options(
            joinedload(models.Devis.tiers),
            joinedload(models.Devis.lignes),
        )
        .filter(models.Devis.id == devis_id)
        .first()
    )
    if not devis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.DEVIS_INTROUVABLE)
    return devis


def _validate_dates(date_devis: datetime, date_validite: datetime) -> None:
    if date_validite <= date_devis:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.DATE_VALIDITE_DOIT_ETRE_POSTERIEURE,
        )


def _compute_lignes(db: Session, lignes: List[LigneDevisCreate]):
    if not lignes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.AU_MOINS_UNE_LIGNE_DE_DEVIS_REQUISE,
        )
    tva_map: dict[int, models.TauxTVA] = {}
    for ligne in lignes:
        if ligne.taux_tva_id not in tva_map:
            tva = db.query(models.TauxTVA).filter(models.TauxTVA.id == ligne.taux_tva_id).first()
            if not tva:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=ErrorMsg.TAUX_TVA_INTROUVABLE_OU_INACTIF,
                )
            tva_map[ligne.taux_tva_id] = tva
        if ligne.article_id is not None:
            if not db.query(models.Article).filter(models.Article.id == ligne.article_id).first():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.ARTICLE_INTROUVABLE)

    total_ht = Decimal("0")
    total_tva = Decimal("0")
    lignes_data = []
    for l in lignes:
        tva = tva_map[l.taux_tva_id]
        ht = arrondir(db, l.quantite * l.prix_unitaire_ht)
        tva_montant = arrondir(db, ht * Decimal(str(tva.taux)) / 100)
        total_ht += ht
        total_tva += tva_montant
        lignes_data.append((l, ht, tva_montant))
    return total_ht, total_tva, lignes_data


# ── Routes CRUD ───────────────────────────────────────────────────────────────

@router.get("", response_model=schemas.PaginatedResponse[DevisResponse])
def list_devis(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    statut: models.DevisStatut = Query(None),
    tiers_id: int = Query(None),
    search: str = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = (
        db.query(models.Devis)
        .options(joinedload(models.Devis.tiers), joinedload(models.Devis.lignes))
        .order_by(models.Devis.id.desc())
    )
    if tiers_id:
        q = q.filter(models.Devis.tiers_id == tiers_id)
    if search:
        q = q.filter(models.Devis.numero.ilike(f"%{search}%"))
    if statut:
        if statut == models.DevisStatut.EXPIRE:
            q = q.filter(models.Devis.statut == models.DevisStatut.ENVOYE)
        else:
            q = q.filter(models.Devis.statut == statut)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    data = [_to_response(d) for d in items]
    if statut:
        data = [d for d in data if d.statut == statut]
    return schemas.PaginatedResponse[DevisResponse](
        data=data,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.get("/{devis_id}", response_model=schemas.ApiResponse[DevisResponse])
def get_devis(
    devis_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    devis = _get_devis_or_404(db, devis_id)
    return schemas.ApiResponse(data=_to_response(devis))


@router.post("", response_model=schemas.ApiResponse[DevisResponse], status_code=status.HTTP_201_CREATED)
def create_devis(
    data: DevisCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    tiers = db.query(models.Tiers).filter(
        models.Tiers.id == data.tiers_id, models.Tiers.is_active == True
    ).first()
    if not tiers:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.TIERS_INTROUVABLE)
    _validate_dates(data.date_devis, data.date_validite)
    total_ht, total_tva, lignes_data = _compute_lignes(db, data.lignes)

    devis = models.Devis(
        numero=_next_numero(db, data.date_devis),
        statut=models.DevisStatut.BROUILLON,
        tiers_id=data.tiers_id,
        date_devis=data.date_devis,
        date_validite=data.date_validite,
        notes=data.notes,
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ht + total_tva,
        user_id=current_user.id,
    )
    try:
        db.add(devis)
        db.flush()
        for l, ht, tva_montant in lignes_data:
            db.add(models.LigneDevis(
                devis_id=devis.id,
                article_id=l.article_id,
                designation=l.designation,
                quantite=l.quantite,
                prix_unitaire_ht=l.prix_unitaire_ht,
                montant_ht=ht,
                montant_tva=tva_montant,
                montant_ttc=ht + tva_montant,
                taux_tva_id=l.taux_tva_id,
            ))
        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.CREATE,
            resource_type="Devis",
            resource_id=str(devis.id),
            details=f"Création devis {devis.numero}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    devis = _get_devis_or_404(db, devis.id)
    return schemas.ApiResponse(data=_to_response(devis), message=SuccessMsg.DEVIS_CREE)


@router.put("/{devis_id}", response_model=schemas.ApiResponse[DevisResponse])
def update_devis(
    devis_id: int,
    data: DevisUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    devis = _get_devis_or_404(db, devis_id)
    if devis.statut != models.DevisStatut.BROUILLON:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_BROUILLON_PEUT_ETRE_MODIFIE,
        )

    if data.tiers_id is not None:
        tiers = db.query(models.Tiers).filter(
            models.Tiers.id == data.tiers_id, models.Tiers.is_active == True
        ).first()
        if not tiers:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.TIERS_INTROUVABLE)
        devis.tiers_id = data.tiers_id

    date_devis = data.date_devis or devis.date_devis
    date_validite = data.date_validite or devis.date_validite
    _validate_dates(date_devis, date_validite)
    devis.date_devis = date_devis
    devis.date_validite = date_validite
    if data.notes is not None:
        devis.notes = data.notes

    if data.lignes is not None:
        total_ht, total_tva, lignes_data = _compute_lignes(db, data.lignes)
        for ligne in list(devis.lignes):
            db.delete(ligne)
        db.flush()
        for l, ht, tva_montant in lignes_data:
            db.add(models.LigneDevis(
                devis_id=devis.id,
                article_id=l.article_id,
                designation=l.designation,
                quantite=l.quantite,
                prix_unitaire_ht=l.prix_unitaire_ht,
                montant_ht=ht,
                montant_tva=tva_montant,
                montant_ttc=ht + tva_montant,
                taux_tva_id=l.taux_tva_id,
            ))
        devis.total_ht = total_ht
        devis.total_tva = total_tva
        devis.total_ttc = total_ht + total_tva

    db.commit()
    devis = _get_devis_or_404(db, devis_id)
    return schemas.ApiResponse(data=_to_response(devis), message=SuccessMsg.DEVIS_MIS_A_JOUR)


@router.delete("/{devis_id}", response_model=schemas.ApiResponse[None])
def delete_devis(
    devis_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_delete),
):
    devis = _get_devis_or_404(db, devis_id)
    if devis.statut != models.DevisStatut.BROUILLON:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_BROUILLON_PEUT_ETRE_SUPPRIME,
        )
    db.delete(devis)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.DEVIS_SUPPRIME)


# ── Transitions ───────────────────────────────────────────────────────────────

@router.post("/{devis_id}/envoyer", response_model=schemas.ApiResponse[DevisResponse])
def envoyer_devis(
    devis_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    devis = _get_devis_or_404(db, devis_id)
    if devis.statut != models.DevisStatut.BROUILLON:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_BROUILLON_PEUT_ETRE_ENVOYE,
        )
    devis.statut = models.DevisStatut.ENVOYE
    db.commit()
    db.refresh(devis)
    return schemas.ApiResponse(data=_to_response(devis), message=SuccessMsg.DEVIS_ENVOYE)


@router.post("/{devis_id}/accepter", response_model=schemas.ApiResponse[DevisResponse])
def accepter_devis(
    devis_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    devis = _get_devis_or_404(db, devis_id)
    if devis.statut != models.DevisStatut.ENVOYE or _est_expire(devis):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_ENVOYE_PEUT_ETRE_ACCEPTE,
        )
    devis.statut = models.DevisStatut.ACCEPTE
    db.commit()
    db.refresh(devis)
    return schemas.ApiResponse(data=_to_response(devis), message=SuccessMsg.DEVIS_ACCEPTE)


@router.post("/{devis_id}/refuser", response_model=schemas.ApiResponse[DevisResponse])
def refuser_devis(
    devis_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    devis = _get_devis_or_404(db, devis_id)
    if devis.statut != models.DevisStatut.ENVOYE:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_ENVOYE_PEUT_ETRE_REFUSE,
        )
    devis.statut = models.DevisStatut.REFUSE
    db.commit()
    db.refresh(devis)
    return schemas.ApiResponse(data=_to_response(devis), message=SuccessMsg.DEVIS_REFUSE)


# ── PDF & conversion (TICKET-160) ─────────────────────────────────────────────

@router.get("/{devis_id}/pdf")
def export_devis_pdf(
    devis_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    devis = (
        db.query(models.Devis)
        .options(
            joinedload(models.Devis.tiers),
            joinedload(models.Devis.lignes).joinedload(models.LigneDevis.taux_tva),
        )
        .filter(models.Devis.id == devis_id)
        .first()
    )
    if not devis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.DEVIS_INTROUVABLE)
    if devis.statut == models.DevisStatut.BROUILLON:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.PDF_INDISPONIBLE_POUR_DEVIS_BROUILLON,
        )
    slug = getattr(request.state, "tenant_slug", None) or "default"
    pdf_bytes = generate_devis_pdf(devis, get_societe_config(db, slug))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{devis.numero}.pdf"'},
    )


@router.post("/{devis_id}/convertir")
def convertir_devis(
    devis_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.FACTURES_WRITE)),
):
    from routers.facturation.factures import FactureResponse, _next_numero as _next_numero_facture

    devis = _get_devis_or_404(db, devis_id)
    if devis.statut == models.DevisStatut.CONVERTI:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=ErrorMsg.DEVIS_DEJA_CONVERTI)
    if devis.statut != models.DevisStatut.ACCEPTE:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.SEUL_UN_DEVIS_ACCEPTE_PEUT_ETRE_CONVERTI,
        )

    date_facture = datetime.now(timezone.utc)
    facture = models.Facture(
        numero=_next_numero_facture(db, "VENTE", date_facture),
        type="VENTE",
        statut="BROUILLON",
        tiers_id=devis.tiers_id,
        date_facture=date_facture,
        reference_externe=devis.numero,
        notes=devis.notes,
        total_ht=devis.total_ht,
        total_tva=devis.total_tva,
        total_ttc=devis.total_ttc,
        user_id=current_user.id,
    )
    try:
        db.add(facture)
        db.flush()
        for ligne in devis.lignes:
            db.add(models.LigneFacture(
                facture_id=facture.id,
                designation=ligne.designation,
                quantite=ligne.quantite,
                prix_unitaire_ht=ligne.prix_unitaire_ht,
                montant_ht=ligne.montant_ht,
                montant_tva=ligne.montant_tva,
                montant_ttc=ligne.montant_ttc,
                taux_tva_id=ligne.taux_tva_id,
            ))
        devis.statut = models.DevisStatut.CONVERTI
        devis.facture_id = facture.id
        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.CREATE,
            resource_type="Devis",
            resource_id=str(devis.id),
            details=f"Conversion devis {devis.numero} en facture {facture.numero}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    result = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .filter(models.Facture.id == facture.id)
        .first()
    )
    return schemas.ApiResponse(
        data=FactureResponse.model_validate(result),
        message=SuccessMsg.DEVIS_CONVERTI,
    )
