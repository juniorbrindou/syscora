from messages import ErrorMsg, SuccessMsg
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel, field_validator

from services.reference_service import prochaine_reference
import models
from devise_service import arrondir
import piece_jointe_service
from services.solde_service import total_avoirs, total_regle
import schemas
from audit_service import get_client_ip, log_audit
from facturation_comptable import generer_ecritures_comptables, contrepasser
from database import get_db
from export_service import (
    ExportFormat, export_to_csv, export_to_xlsx,
    make_csv_response, make_xlsx_response, _today_str, check_export_limit,
)
from pdf_service import generate_facture_pdf, get_societe_config
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/factures", tags=["Facturation"])

_require_read = PermissionChecker(Permission.FACTURES_READ)
_require_write = PermissionChecker(Permission.FACTURES_WRITE)


# ── Schemas Facturation ───────────────────────────────────────────────────────

class StatutFacture(str):
    BROUILLON = "BROUILLON"
    EMISE = "EMISE"
    PAYEE = "PAYEE"
    ANNULEE = "ANNULEE"


class LigneFactureCreate(BaseModel):
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    taux_tva_id: int

    @field_validator("quantite", "prix_unitaire_ht", mode="before")
    @classmethod
    def round_val(cls, v) -> Decimal:
        return round(Decimal(str(v)), 4)


class LigneFactureResponse(BaseModel):
    id: int
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    taux_tva_id: int
    taux_tva: Optional[schemas.TauxTVAResponse] = None

    model_config = {"from_attributes": True}


class FactureCreate(BaseModel):
    tiers_id: int
    type: str = "VENTE"  # VENTE | ACHAT
    date_facture: datetime
    date_echeance: Optional[datetime] = None
    reference_externe: Optional[str] = None
    notes: Optional[str] = None
    lignes: List[LigneFactureCreate]

    @field_validator("type")
    @classmethod
    def type_valid(cls, v: str) -> str:
        if v not in ("VENTE", "ACHAT"):
            raise ValueError("Le type doit être VENTE ou ACHAT")
        return v


class FactureResponse(BaseModel):
    id: int
    numero: str
    type: str
    statut: str
    tiers_id: int
    date_facture: datetime
    date_echeance: Optional[datetime]
    reference_externe: Optional[str]
    notes: Optional[str]
    total_ht: Decimal
    total_tva: Decimal
    total_ttc: Decimal
    ecriture_gl_id: Optional[int] = None
    user_id: int
    created_at: datetime
    tiers: Optional[schemas.TiersResponse] = None
    lignes: List[LigneFactureResponse] = []
    ecriture: Optional[schemas.EcritureGLResponse] = None

    model_config = {"from_attributes": True}


# ── Routes ────────────────────────────────────────────────────────────────────

def _calculer(db: Session, data: "FactureCreate"):
    """Valide les taux de TVA et calcule les totaux : (total_ht, total_tva, [(ligne, ht, tva)])."""
    tva_map = {}
    for ligne in data.lignes:
        if ligne.taux_tva_id not in tva_map:
            tva = db.query(models.TauxTVA).filter(models.TauxTVA.id == ligne.taux_tva_id).first()
            if not tva:
                raise HTTPException(status_code=404, detail=f"Taux TVA {ligne.taux_tva_id} introuvable")
            tva_map[ligne.taux_tva_id] = tva
    total_ht = Decimal("0")
    total_tva = Decimal("0")
    lignes_data = []
    for l in data.lignes:
        tva = tva_map[l.taux_tva_id]
        ht = arrondir(db, l.quantite * l.prix_unitaire_ht)
        tva_montant = arrondir(db, ht * Decimal(str(tva.taux)) / 100)
        total_ht += ht
        total_tva += tva_montant
        lignes_data.append((l, ht, tva_montant))
    return total_ht, total_tva, lignes_data


@router.get("", response_model=schemas.PaginatedResponse[FactureResponse])
def list_factures(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    type: str = Query(None),
    statut: str = Query(None),
    tiers_id: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .order_by(models.Facture.date_facture.desc(), models.Facture.id.desc())
    )
    if type:
        q = q.filter(models.Facture.type == type)
    if statut:
        q = q.filter(models.Facture.statut == statut)
    if tiers_id:
        q = q.filter(models.Facture.tiers_id == tiers_id)

    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[FactureResponse](
        data=[FactureResponse.model_validate(f) for f in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[FactureResponse], status_code=status.HTTP_201_CREATED)
def create_facture(
    data: FactureCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    tiers = db.query(models.Tiers).filter(models.Tiers.id == data.tiers_id, models.Tiers.is_active == True).first()
    if not tiers:
        raise HTTPException(status_code=404, detail=ErrorMsg.TIERS_INTROUVABLE)

    total_ht, total_tva, lignes_data = _calculer(db, data)
    total_ttc = total_ht + total_tva
    numero = _next_numero(db, data.type, data.date_facture)

    facture = models.Facture(
        numero=numero,
        type=data.type,
        statut="BROUILLON",
        tiers_id=data.tiers_id,
        date_facture=data.date_facture,
        date_echeance=data.date_echeance,
        reference_externe=data.reference_externe,
        notes=data.notes,
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ttc,
        user_id=current_user.id,
    )
    try:
        db.add(facture)
        db.flush()

        for l, ht, tva_montant in lignes_data:
            ligne = models.LigneFacture(
                facture_id=facture.id,
                designation=l.designation,
                quantite=l.quantite,
                prix_unitaire_ht=l.prix_unitaire_ht,
                montant_ht=ht,
                montant_tva=tva_montant,
                montant_ttc=ht + tva_montant,
                taux_tva_id=l.taux_tva_id,
            )
            db.add(ligne)

        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.CREATE,
            resource_type="Facture",
            resource_id=str(facture.id),
            details=f"Création facture {numero}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
        db.refresh(facture)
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
    return schemas.ApiResponse(data=FactureResponse.model_validate(result), message=SuccessMsg.FACTURE_CREEE_AVEC_SUCCES)


def _charger_brouillon(db: Session, facture_id: int) -> models.Facture:
    facture = db.query(models.Facture).filter(models.Facture.id == facture_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    if facture.statut != "BROUILLON":
        raise HTTPException(status_code=400, detail="Seule une facture au statut BROUILLON peut être modifiée ou supprimée.")
    return facture


@router.put("/{facture_id}", response_model=schemas.ApiResponse[FactureResponse])
def modifier_brouillon(
    facture_id: int,
    data: FactureCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    """Modifie un brouillon (tiers, dates, lignes). Le numéro est conservé ; une facture émise n'est plus modifiable."""
    facture = _charger_brouillon(db, facture_id)
    if not db.query(models.Tiers).filter(models.Tiers.id == data.tiers_id, models.Tiers.is_active == True).first():  # noqa: E712
        raise HTTPException(status_code=404, detail=ErrorMsg.TIERS_INTROUVABLE)
    total_ht, total_tva, lignes_data = _calculer(db, data)
    try:
        facture.tiers_id = data.tiers_id
        facture.type = data.type
        facture.date_facture = data.date_facture
        facture.date_echeance = data.date_echeance
        facture.reference_externe = data.reference_externe
        facture.notes = data.notes
        facture.total_ht, facture.total_tva, facture.total_ttc = total_ht, total_tva, total_ht + total_tva
        facture.lignes = [
            models.LigneFacture(
                designation=l.designation, quantite=l.quantite, prix_unitaire_ht=l.prix_unitaire_ht,
                montant_ht=ht, montant_tva=tva_montant, montant_ttc=ht + tva_montant, taux_tva_id=l.taux_tva_id,
            )
            for l, ht, tva_montant in lignes_data
        ]
        log_audit(
            db, user_id=current_user.id, action=models.ActionAudit.UPDATE, resource_type="Facture",
            resource_id=str(facture.id), details=f"Modification du brouillon {facture.numero}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    result = (
        db.query(models.Facture)
        .options(joinedload(models.Facture.tiers), joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva))
        .filter(models.Facture.id == facture_id).first()
    )
    return schemas.ApiResponse(data=FactureResponse.model_validate(result), message="Brouillon modifié")


@router.delete("/{facture_id}", response_model=schemas.ApiResponse[None])
def supprimer_brouillon(
    facture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    """Supprime un brouillon (aucune écriture comptable, aucun paiement). Les factures émises s'annulent, elles ne se suppriment pas."""
    facture = _charger_brouillon(db, facture_id)
    if facture.ecriture_gl_id or db.query(models.Paiement.id).filter(models.Paiement.facture_id == facture.id).first():
        raise HTTPException(status_code=400, detail="Ce brouillon est déjà rattaché à une écriture ou à un paiement.")
    numero = facture.numero
    slug = getattr(http_request.state, "tenant_slug", None) or "default"
    for piece in db.query(models.PieceJointe).filter(
        models.PieceJointe.entite_type == models.EntitePieceJointe.FACTURE, models.PieceJointe.entite_id == facture.id
    ).all():
        piece_jointe_service.supprimer(db, tenant_slug=slug, piece=piece)
    try:
        db.delete(facture)
        log_audit(
            db, user_id=current_user.id, action=models.ActionAudit.DELETE, resource_type="Facture",
            resource_id=str(facture_id), details=f"Suppression du brouillon {numero}",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return schemas.ApiResponse(data=None, message="Brouillon supprimé")


@router.get("/export")
def export_factures(
    type: str = Query(None),
    statut: str = Query(None),
    tiers_id: int = Query(None),
    format: ExportFormat = Query(ExportFormat.XLSX),
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.FACTURES_READ, Permission.EXPORT_READ)),
):
    q = (
        db.query(models.Facture)
        .options(joinedload(models.Facture.tiers))
        .order_by(models.Facture.date_facture.desc())
    )
    if type:
        q = q.filter(models.Facture.type == type)
    if statut:
        q = q.filter(models.Facture.statut == statut)
    if tiers_id:
        q = q.filter(models.Facture.tiers_id == tiers_id)

    all_factures = q.all()
    check_export_limit(all_factures)

    cols = ["Numéro", "Type", "Statut", "Tiers", "Date facture", "Date échéance",
            "Total HT", "Total TVA", "Total TTC"]
    rows = []
    total_ht = total_tva = total_ttc = 0.0
    for f in all_factures:
        rows.append([
            f.numero,
            f.type,
            f.statut,
            f.tiers.raison_sociale if f.tiers else "",
            f.date_facture.strftime("%Y-%m-%d"),
            f.date_echeance.strftime("%Y-%m-%d") if f.date_echeance else "",
            float(f.total_ht),
            float(f.total_tva),
            float(f.total_ttc),
        ])
        total_ht += float(f.total_ht)
        total_tva += float(f.total_tva)
        total_ttc += float(f.total_ttc)

    filename = f"syscora-factures-{_today_str()}.{format.value}"
    if format == ExportFormat.CSV:
        return make_csv_response(export_to_csv(cols, rows), filename)
    totaux = ["TOTAL", "", "", "", "", "",
              round(total_ht, 2), round(total_tva, 2), round(total_ttc, 2)]
    return make_xlsx_response(export_to_xlsx("Factures", cols, rows, totaux), filename)


@router.get("/{facture_id}", response_model=schemas.ApiResponse[FactureResponse])
def get_facture(
    facture_id: int,
    include: Optional[str] = Query(None, description="Relations à inclure, ex. ecriture"),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    options = [
        joinedload(models.Facture.tiers),
        joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
    ]
    if include and "ecriture" in include:
        options.append(
            joinedload(models.Facture.ecriture_gl)
            .joinedload(models.EcritureGrandLivre.journal)
        )
        options.append(
            joinedload(models.Facture.ecriture_gl)
            .joinedload(models.EcritureGrandLivre.lignes)
            .joinedload(models.LigneEcriture.compte)
        )

    facture = (
        db.query(models.Facture)
        .options(*options)
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    data = FactureResponse.model_validate(facture)
    if include and "ecriture" in include and facture.ecriture_gl:
        data.ecriture = schemas.EcritureGLResponse.model_validate(facture.ecriture_gl)
    return schemas.ApiResponse(data=data)


@router.get(
    "/{facture_id}/pdf",
    response_class=Response,
    responses={
        200: {
            "content": {"application/pdf": {}},
            "description": "Document PDF de la facture",
        },
        400: {"description": "Facture non éligible (brouillon ou annulée)"},
        403: {"description": "Permission factures.read requise"},
        404: {"description": "Facture introuvable"},
    },
    summary="Exporter une facture en PDF",
    description=(
        "Génère un PDF téléchargeable ; un brouillon porte la mention « BROUILLON ». "
        "Les factures annulées sont refusées."
    ),
)
def export_facture_pdf(
    facture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.FACTURES_READ)),
):
    facture = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    if facture.statut == "ANNULEE":
        raise HTTPException(
            status_code=400,
            detail=ErrorMsg.IMPOSSIBLE_DE_GENERER_UN_PDF_POUR_UNE_FACTURE,
        )

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.EXPORT,
        resource_type="Facture",
        resource_id=str(facture.id),
        details=f"Export PDF facture {facture.numero}",
        ip_address=get_client_ip(http_request),
        commit=True,
    )

    slug = getattr(http_request.state, "tenant_slug", None) or "default"
    pdf_bytes = generate_facture_pdf(facture, get_societe_config(db, slug))
    filename = f"{facture.numero}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/{facture_id}/emettre", response_model=schemas.ApiResponse[FactureResponse])
def emettre_facture(
    facture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_write),
):
    """Émet la facture et génère les écritures comptables automatiquement."""
    facture = (
        db.query(models.Facture)
        .options(joinedload(models.Facture.lignes))
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    factura = facture
    if factura.statut != "BROUILLON":
        raise HTTPException(status_code=400, detail=f"La facture est déjà en statut '{factura.statut}'")

    generer_ecritures_comptables(db, factura, current_user)
    factura.statut = "EMISE"
    db.flush()

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="Facture",
        resource_id=str(factura.id),
        details=f"Émission facture {factura.numero}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(factura)
    result = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .filter(models.Facture.id == factura.id)
        .first()
    )
    return schemas.ApiResponse(data=FactureResponse.model_validate(result), message=SuccessMsg.FACTURE_EMISE_ECRITURES_COMPTABLES_GENEREES)


@router.patch("/{facture_id}/annuler", response_model=schemas.ApiResponse[None])
def annuler_facture(
    facture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.FACTURES_DELETE)),
):
    facture = db.query(models.Facture).filter(models.Facture.id == facture_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    if facture.statut == "ANNULEE":
        raise HTTPException(status_code=400, detail=ErrorMsg.FACTURE_DEJA_ANNULEE)
    if facture.statut == "PAYEE":
        raise HTTPException(status_code=400, detail=ErrorMsg.IMPOSSIBLE_D_ANNULER_UNE_FACTURE_PAYEE)
    if total_regle(db, facture.id) > 0:
        raise HTTPException(status_code=400, detail="Cette facture a des règlements : supprimez-les avant de l'annuler, ou émettez un avoir.")
    if total_avoirs(db, facture.id) > 0:
        raise HTTPException(status_code=400, detail="Cette facture a des avoirs émis : annulez-les avant d'annuler la facture.")
    if facture.statut == "EMISE":
        contrepasser(db, facture.ecriture_gl_id, current_user)
    facture.statut = "ANNULEE"
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="Facture",
        resource_id=str(facture_id),
        details=f"Annulation facture {facture.numero}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.FACTURE_ANNULEE)


# ── Factur-X (TICKET-164) ─────────────────────────────────────────────────────

def _get_facture_facturx(db: Session, facture_id: int) -> models.Facture:
    facture = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    if facture.type != "VENTE":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.FACTURX_FACTURE_VENTE_UNIQUEMENT,
        )
    if facture.statut not in ("EMISE", "PAYEE"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.FACTURX_FACTURE_NON_EMISE,
        )
    return facture


@router.get("/{facture_id}/facturx/verifier")
def verifier_facturx(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    import facturx_service
    from pdf_service import get_societe_config

    facture = _get_facture_facturx(db, facture_id)
    manquants = facturx_service.verifier_champs_legaux(facture, get_societe_config(db))
    return schemas.ApiResponse(data={"conforme": not manquants, "champs_manquants": manquants})


@router.get("/{facture_id}/facturx")
def export_facturx(
    facture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(_require_read),
):
    import facturx_service
    from pdf_service import get_societe_config

    slug = getattr(http_request.state, "tenant_slug", None) or "default"
    facture = _get_facture_facturx(db, facture_id)
    manquants = facturx_service.verifier_champs_legaux(facture, get_societe_config(db, slug))
    if manquants:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{ErrorMsg.FACTURX_CHAMPS_MANQUANTS} : {', '.join(manquants)}",
        )

    pdf_bytes = facturx_service.generate_facturx_pdf(facture, db, slug)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.EXPORT,
        resource_type="Facture",
        resource_id=str(facture.id),
        details=f"Export Factur-X facture {facture.numero}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    filename = f"facturx-{facture.numero}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _next_numero(db: Session, type_facture: str, date: datetime) -> str:
    prefix = "VTE" if type_facture == "VENTE" else "ACH"
    year = date.strftime("%Y")
    return prochaine_reference(db, models.Facture.numero, f"F-{prefix}-{year}", 4)
