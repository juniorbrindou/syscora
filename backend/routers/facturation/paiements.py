"""
Suivi des paiements — règlement des factures.

À l'enregistrement d'un paiement :
1. Crée une écriture GL automatique (Banque ↔ Tiers)
2. Lettrage automatique du compte tiers (411/401) entre la ligne de la facture et le paiement
3. Passe la facture en PAYEE si le total réglé atteint le montant TTC
"""
from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session, joinedload

from services.reference_service import prochaine_reference
import models
from matching_service import compte_gl_cible
from services.gl_posting import contrepasser
from services.solde_service import actualiser_statut, reste_du
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from gl_validation import assert_ecriture_equilibree
from periode_service import assert_date_ecriture_autorisee
from plan_compte_service import get_active_plan, get_compte
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Paiements"])


def _sym(db) -> str:
    from devise_service import resolve_devise, symbole
    return symbole(resolve_devise(db, db.query(models.ParametresSociete).filter(models.ParametresSociete.id == 1).first()))


# ── Schemas ───────────────────────────────────────────────────────────────────

class PaiementCreate(BaseModel):
    montant: Decimal
    date_paiement: datetime
    mode: models.ModePaiement = models.ModePaiement.VIREMENT
    compte_bancaire_id: int
    reference: Optional[str] = None

    @field_validator("montant", mode="before")
    @classmethod
    def montant_positive(cls, v) -> Decimal:
        v = round(Decimal(str(v)), 2)
        if v <= 0:
            raise ValueError("Le montant doit être strictement positif")
        return v


class PaiementResponse(BaseModel):
    id: int
    facture_id: int
    montant: Decimal
    date_paiement: datetime
    mode: models.ModePaiement
    compte_bancaire_id: Optional[int]
    ecriture_gl_id: Optional[int]
    reference: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/factures/{facture_id}/solde", response_model=schemas.ApiResponse[dict])
def solde_facture(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    facture = db.get(models.Facture, facture_id)
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    return schemas.ApiResponse(data={"total_ttc": str(facture.total_ttc), "reste_du": str(reste_du(db, facture))})


@router.get("/factures/{facture_id}/paiements",
            response_model=schemas.ApiResponse[List[PaiementResponse]])
def list_paiements(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    facture = db.query(models.Facture).filter(models.Facture.id == facture_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)

    paiements = (
        db.query(models.Paiement)
        .filter(models.Paiement.facture_id == facture_id)
        .order_by(models.Paiement.date_paiement)
        .all()
    )
    total_regle = sum(Decimal(str(p.montant)) for p in paiements)

    return schemas.ApiResponse(
        data=[PaiementResponse.model_validate(p) for p in paiements],
        message=f"Total réglé : {total_regle} / {facture.total_ttc} {_sym(db)}"
    )


@router.post("/factures/{facture_id}/paiements",
             response_model=schemas.ApiResponse[PaiementResponse],
             status_code=status.HTTP_201_CREATED)
def enregistrer_paiement(
    facture_id: int,
    data: PaiementCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Enregistre un règlement partiel ou total d'une facture.
    Génère automatiquement l'écriture GL et le lettrage du compte tiers.
    """
    # Verrou de ligne : deux règlements simultanés d'une même facture s'exécutent l'un après l'autre,
    # le second voit donc les paiements du premier avant de contrôler le restant dû.
    db.query(models.Facture.id).filter(models.Facture.id == facture_id).with_for_update().first()
    facture = (
        db.query(models.Facture)
        .options(joinedload(models.Facture.paiements))
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail=ErrorMsg.FACTURE_INTROUVABLE)
    if facture.statut == "ANNULEE":
        raise HTTPException(status_code=400, detail=ErrorMsg.IMPOSSIBLE_DE_REGLER_UNE_FACTURE_ANNULEE)
    if facture.statut == "PAYEE":
        raise HTTPException(status_code=400, detail=ErrorMsg.FACTURE_DEJA_INTEGRALEMENT_REGLEE)
    if facture.statut == "BROUILLON":
        raise HTTPException(status_code=400, detail=ErrorMsg.LA_FACTURE_DOIT_ETRE_EMISE_AVANT_D_ETRE)

    # Vérifier le montant restant dû
    restant_du = reste_du(db, facture)
    if data.montant > restant_du + Decimal("0.01"):
        raise HTTPException(
            status_code=400,
            detail=f"Le montant ({data.montant}) dépasse le restant dû ({restant_du:.2f} {_sym(db)})"
        )

    # Vérifier le compte bancaire
    compte_banque = db.query(models.CompteBancaire).filter(
        models.CompteBancaire.id == data.compte_bancaire_id,
        models.CompteBancaire.is_active == True,
    ).first()
    if not compte_banque:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_BANCAIRE_INTROUVABLE)

    # Créer l'écriture GL
    ecriture_gl = _creer_ecriture_paiement(db, facture, data, compte_banque, current_user)

    # Enregistrer le paiement
    paiement = models.Paiement(
        facture_id=facture_id,
        montant=data.montant,
        date_paiement=data.date_paiement,
        mode=data.mode,
        compte_bancaire_id=data.compte_bancaire_id,
        ecriture_gl_id=ecriture_gl.id if ecriture_gl else None,
        reference=data.reference,
    )
    db.add(paiement)
    db.flush()

    # Mettre à jour le statut si totalement réglé
    actualiser_statut(db, facture)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="Paiement",
        resource_id=str(paiement.id),
        details=f"Paiement facture {facture.numero} — {data.montant} {_sym(db)}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(paiement)

    return schemas.ApiResponse(
        data=PaiementResponse.model_validate(paiement),
        message=SuccessMsg.PAIEMENT_ENREGISTRE + (" — Facture soldée" if facture.statut == "PAYEE" else
                                          f" — Reste dû : {restant_du - data.montant:.2f} {_sym(db)}")
    )


@router.delete("/paiements/{paiement_id}", response_model=schemas.ApiResponse[None])
def supprimer_paiement(
    paiement_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.FACTURES_DELETE)),
):
    paiement = db.query(models.Paiement).filter(models.Paiement.id == paiement_id).first()
    if not paiement:
        raise HTTPException(status_code=404, detail=ErrorMsg.PAIEMENT_INTROUVABLE)

    facture = db.query(models.Facture).filter(models.Facture.id == paiement.facture_id).first()

    # L'écriture du règlement reste au grand livre : elle est contre-passée.
    if paiement.ecriture_gl_id:
        ecriture = db.get(models.EcritureGrandLivre, paiement.ecriture_gl_id)
        if ecriture:
            for lg in ecriture.lignes:
                if lg.lettre:
                    _delettrer_groupe(db, lg.compte_id, lg.lettre)
            contrepasser(db, ecriture.id, current_user)

    db.delete(paiement)

    if facture:
        actualiser_statut(db, facture)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="Paiement",
        resource_id=str(paiement_id),
        details=f"Annulation paiement facture {facture.numero if facture else paiement.facture_id}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.PAIEMENT_ANNULE_ET_ECRITURE_GL_SUPPRIMEE)


# ── Helpers privés ────────────────────────────────────────────────────────────

def _creer_ecriture_paiement(
    db: Session,
    facture: models.Facture,
    data: PaiementCreate,
    compte_banque: models.CompteBancaire,
    user: models.User,
) -> Optional[models.EcritureGrandLivre]:
    """Génère l'écriture GL du paiement et tente le lettrage automatique."""

    # Déterminer les comptes tiers et banque
    plan = get_active_plan(db)
    especes = data.mode == models.ModePaiement.ESPECES
    caisse = get_compte(db, models.PlanCompteRole.CAISSE, plan=plan, required=False) if especes else None
    compte_gl_banque = caisse or db.get(models.CompteGeneral, compte_gl_cible(db, compte_banque))
    compte_gl_tiers = get_compte(
        db,
        models.PlanCompteRole.CLIENT_COLLECTIF if facture.type == "VENTE" else models.PlanCompteRole.FOURNISSEUR_COLLECTIF,
        plan=plan,
        required=False,
    )

    # Trouver le journal banque
    journal = db.query(models.Journal).filter(models.Journal.code == ("CAI" if caisse else "BNQ")).first() \
        or db.query(models.Journal).filter(models.Journal.code == "BNQ").first()

    if not all([compte_gl_banque, compte_gl_tiers, journal]):
        return None

    assert_date_ecriture_autorisee(db, data.date_paiement)

    # Référence de l'écriture
    date_str = data.date_paiement.strftime("%Y%m%d")
    reference = prochaine_reference(db, models.EcritureGrandLivre.reference, f"GL-{journal.code}-{date_str}", 4)

    ecriture = models.EcritureGrandLivre(
        reference=reference,
        date_ecriture=data.date_paiement,
        libelle=f"Règlement facture {facture.numero}" + (f" — {data.reference}" if data.reference else ""),
        journal_id=journal.id,
        user_id=user.id,
    )
    db.add(ecriture)
    db.flush()

    if facture.type == "VENTE":
        # Encaissement : Débit Banque / Crédit Client
        lg_banque = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_banque.id,
            libelle=f"Règlement {data.mode.value} — {facture.numero}",
            debit=data.montant,
            credit=Decimal("0"),
        )
        lg_tiers = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_tiers.id,
            libelle=f"Règlement client — {facture.numero}",
            debit=Decimal("0"),
            credit=data.montant,
        )
    else:
        # Décaissement : Débit Fournisseur / Crédit Banque
        lg_tiers = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_tiers.id,
            libelle=f"Règlement fournisseur — {facture.numero}",
            debit=data.montant,
            credit=Decimal("0"),
        )
        lg_banque = models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_gl_banque.id,
            libelle=f"Paiement {data.mode.value} — {facture.numero}",
            debit=Decimal("0"),
            credit=data.montant,
        )

    assert_ecriture_equilibree([lg_banque, lg_tiers])
    db.add(lg_banque)
    db.add(lg_tiers)
    db.flush()

    # Lettrage automatique du compte tiers
    _lettrage_auto(db, facture, lg_tiers, compte_gl_tiers.id)

    return ecriture


def _lettrage_auto(
    db: Session,
    facture: models.Facture,
    lg_paiement: models.LigneEcriture,
    compte_tiers_id: int,
):
    """
    Tente de lettrer automatiquement la ligne tiers du paiement
    avec la ligne tiers de la facture d'origine.
    """
    from routers.compta.lettrage import _next_lettre

    # Trouver les lignes de l'écriture GL de la facture sur le même compte tiers
    # (générée lors de l'émission)
    lignes_facture = (
        db.query(models.LigneEcriture)
        .join(models.EcritureGrandLivre)
        .filter(
            models.LigneEcriture.compte_id == compte_tiers_id,
            models.LigneEcriture.lettre.is_(None),
            models.LigneEcriture.id != lg_paiement.id,
            models.EcritureGrandLivre.libelle.like(f"%{facture.numero}%"),
        )
        .all()
    )

    if not lignes_facture:
        return

    # Vérifier l'équilibre pour le lettrage
    total_d = sum(Decimal(str(lg.debit)) for lg in lignes_facture) + Decimal(str(lg_paiement.debit))
    total_c = sum(Decimal(str(lg.credit)) for lg in lignes_facture) + Decimal(str(lg_paiement.credit))

    if abs(total_d - total_c) > Decimal("0.01"):
        return  # Paiement partiel — on ne letre pas encore

    lettre = _next_lettre(db, compte_tiers_id)
    now = datetime.now(timezone.utc)

    for lg in lignes_facture:
        lg.lettre = lettre
        lg.date_lettrage = now

    lg_paiement.lettre = lettre
    lg_paiement.date_lettrage = now


def _delettrer_groupe(db: Session, compte_id: int, lettre: str):
    lignes = db.query(models.LigneEcriture).filter(
        models.LigneEcriture.compte_id == compte_id,
        models.LigneEcriture.lettre == lettre,
    ).all()
    for lg in lignes:
        lg.lettre = None
        lg.date_lettrage = None
