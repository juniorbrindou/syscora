from datetime import datetime, timezone, date
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel, field_validator

import models
import schemas
from auth import get_current_user, require_admin
from database import get_db

router = APIRouter(prefix="/factures", tags=["Facturation"])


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
    user_id: int
    created_at: datetime
    tiers: Optional[schemas.TiersResponse] = None
    lignes: List[LigneFactureResponse] = []

    model_config = {"from_attributes": True}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=schemas.PaginatedResponse[FactureResponse])
def list_factures(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    type: str = Query(None),
    statut: str = Query(None),
    tiers_id: int = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .order_by(models.Facture.date_facture.desc())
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
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    tiers = db.query(models.Tiers).filter(models.Tiers.id == data.tiers_id, models.Tiers.is_active == True).first()
    if not tiers:
        raise HTTPException(status_code=404, detail="Tiers introuvable")

    # Validate taux TVA
    tva_map = {}
    for ligne in data.lignes:
        if ligne.taux_tva_id not in tva_map:
            tva = db.query(models.TauxTVA).filter(models.TauxTVA.id == ligne.taux_tva_id).first()
            if not tva:
                raise HTTPException(status_code=404, detail=f"Taux TVA {ligne.taux_tva_id} introuvable")
            tva_map[ligne.taux_tva_id] = tva

    # Calculate totals
    total_ht = Decimal("0")
    total_tva = Decimal("0")
    lignes_data = []
    for l in data.lignes:
        tva = tva_map[l.taux_tva_id]
        ht = round(l.quantite * l.prix_unitaire_ht, 2)
        tva_montant = round(ht * Decimal(str(tva.taux)) / 100, 2)
        total_ht += ht
        total_tva += tva_montant
        lignes_data.append((l, ht, tva_montant))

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

    db.commit()
    db.refresh(facture)

    result = (
        db.query(models.Facture)
        .options(
            joinedload(models.Facture.tiers),
            joinedload(models.Facture.lignes).joinedload(models.LigneFacture.taux_tva),
        )
        .filter(models.Facture.id == facture.id)
        .first()
    )
    return schemas.ApiResponse(data=FactureResponse.model_validate(result), message="Facture créée avec succès")


@router.get("/{facture_id}", response_model=schemas.ApiResponse[FactureResponse])
def get_facture(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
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
        raise HTTPException(status_code=404, detail="Facture introuvable")
    return schemas.ApiResponse(data=FactureResponse.model_validate(facture))


@router.patch("/{facture_id}/emettre", response_model=schemas.ApiResponse[FactureResponse])
def emettre_facture(
    facture_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Émet la facture et génère les écritures comptables automatiquement."""
    facture = (
        db.query(models.Facture)
        .options(joinedload(models.Facture.lignes))
        .filter(models.Facture.id == facture_id)
        .first()
    )
    if not facture:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    factura = facture
    if factura.statut != "BROUILLON":
        raise HTTPException(status_code=400, detail=f"La facture est déjà en statut '{factura.statut}'")

    factura.statut = "EMISE"
    db.flush()

    _generer_ecritures_comptables(db, factura, current_user)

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
    return schemas.ApiResponse(data=FactureResponse.model_validate(result), message="Facture émise — écritures comptables générées")


@router.patch("/{facture_id}/annuler", response_model=schemas.ApiResponse[None])
def annuler_facture(
    facture_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    facture = db.query(models.Facture).filter(models.Facture.id == facture_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    if facture.statut == "ANNULEE":
        raise HTTPException(status_code=400, detail="Facture déjà annulée")
    facture.statut = "ANNULEE"
    db.commit()
    return schemas.ApiResponse[None](message="Facture annulée")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _next_numero(db: Session, type_facture: str, date: datetime) -> str:
    prefix = "VTE" if type_facture == "VENTE" else "ACH"
    year = date.strftime("%Y")
    count = db.query(models.Facture).filter(
        models.Facture.numero.like(f"F-{prefix}-{year}-%")
    ).count()
    return f"F-{prefix}-{year}-{count + 1:04d}"


def _generer_ecritures_comptables(db: Session, facture: "models.Facture", user: models.User):
    """
    Génère les écritures GL automatiquement à l'émission d'une facture.

    Vente : Débit 411xxx (Client) / Crédit 7xxx (Produit) + 445700 (TVA collectée)
    Achat : Débit 6xxx (Charge) + 445660 (TVA déductible) / Crédit 401xxx (Fournisseur)
    """
    journal_code = "VTE" if facture.type == "VENTE" else "ACH"
    journal = db.query(models.Journal).filter(models.Journal.code == journal_code).first()
    if not journal:
        return  # Journal non configuré, on passe sans erreur

    if facture.type == "VENTE":
        compte_tiers = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "411000").first()
        compte_tva = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "445700").first()
        compte_produit_default = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "706000").first()
    else:
        compte_tiers = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "401000").first()
        compte_tva = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "445660").first()
        compte_produit_default = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == "607000").first()

    if not all([compte_tiers, compte_tva, compte_produit_default, journal]):
        return

    # Référence écriture
    count = db.query(models.EcritureGrandLivre).filter(
        models.EcritureGrandLivre.reference.like(f"GL-{journal_code}-%")
    ).count()
    reference = f"GL-{journal_code}-{facture.date_facture.strftime('%Y%m%d')}-{count + 1:04d}"

    ecriture = models.EcritureGrandLivre(
        reference=reference,
        date_ecriture=facture.date_facture,
        libelle=f"Facture {facture.numero}",
        journal_id=journal.id,
        user_id=user.id,
    )
    db.add(ecriture)
    db.flush()

    lignes = []
    if facture.type == "VENTE":
        # Débit client (TTC)
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Facture {facture.numero} — Client",
            debit=facture.total_ttc,
            credit=Decimal("0"),
        ))
        # Crédit produit (HT)
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit_default.id,
            libelle=f"Facture {facture.numero} — Prestation HT",
            debit=Decimal("0"),
            credit=facture.total_ht,
        ))
        # Crédit TVA
        if facture.total_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Facture {facture.numero} — TVA collectée",
                debit=Decimal("0"),
                credit=facture.total_tva,
            ))
    else:  # ACHAT
        # Débit charge (HT)
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit_default.id,
            libelle=f"Facture {facture.numero} — Charge HT",
            debit=facture.total_ht,
            credit=Decimal("0"),
        ))
        # Débit TVA déductible
        if facture.total_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Facture {facture.numero} — TVA déductible",
                debit=facture.total_tva,
                credit=Decimal("0"),
            ))
        # Crédit fournisseur (TTC)
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Facture {facture.numero} — Fournisseur",
            debit=Decimal("0"),
            credit=facture.total_ttc,
        ))

    for l in lignes:
        db.add(l)
    db.flush()
