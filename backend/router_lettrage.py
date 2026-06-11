"""
Lettrage comptable — rapprochement des écritures sur un compte général.

Le lettrage consiste à associer des LigneEcriture qui s'annulent mutuellement
sur un compte (ex: facture client 411 + règlement 411 = lettrées).
Règle : sum(débit) == sum(crédit) pour les lignes du même groupe/lettre.
"""
from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Lettrage"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class LettrageCreate(BaseModel):
    compte_id: int
    ligne_ids: List[int]


class LigneNonLettreeResponse(BaseModel):
    id: int
    ecriture_id: int
    ecriture_reference: str
    ecriture_date: str
    libelle: Optional[str]
    debit: Decimal
    credit: Decimal
    solde: Decimal
    lettre: Optional[str]

    model_config = {"from_attributes": True}


class LettrageResponse(BaseModel):
    lettre: str
    compte_id: int
    nb_lignes: int
    total_debit: Decimal
    total_credit: Decimal


# ── Helpers ───────────────────────────────────────────────────────────────────

def _next_lettre(db: Session, compte_id: int) -> str:
    """Génère la prochaine lettre disponible pour un compte (A→Z, puis AA→AZ...)."""
    from sqlalchemy import func
    result = (
        db.query(func.max(models.LigneEcriture.lettre))
        .filter(
            models.LigneEcriture.compte_id == compte_id,
            models.LigneEcriture.lettre.isnot(None),
        )
        .scalar()
    )
    if result is None:
        return "A"

    # Incrément alphabétique : A→B, Z→AA, AZ→BA
    def increment(s: str) -> str:
        chars = list(s)
        i = len(chars) - 1
        while i >= 0:
            if chars[i] < "Z":
                chars[i] = chr(ord(chars[i]) + 1)
                return "".join(chars)
            chars[i] = "A"
            i -= 1
        return "A" + "".join(chars)

    return increment(result)


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/comptes-generaux/{compte_id}/non-lettrees",
            response_model=schemas.PaginatedResponse[LigneNonLettreeResponse])
def lignes_non_lettrees(
    compte_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    include_lettrees: bool = Query(False),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """Liste les lignes d'écriture d'un compte, filtrable par statut de lettrage."""
    if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == compte_id).first():
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_GENERAL_INTROUVABLE)

    q = (
        db.query(models.LigneEcriture)
        .options(joinedload(models.LigneEcriture.ecriture))
        .filter(models.LigneEcriture.compte_id == compte_id)
        .order_by(models.LigneEcriture.id)
    )
    if not include_lettrees:
        q = q.filter(models.LigneEcriture.lettre.is_(None))

    total = q.count()
    items = q.offset(skip).limit(limit).all()

    result = []
    for lg in items:
        solde = Decimal(str(lg.debit)) - Decimal(str(lg.credit))
        result.append(LigneNonLettreeResponse(
            id=lg.id,
            ecriture_id=lg.ecriture_id,
            ecriture_reference=lg.ecriture.reference if lg.ecriture else "",
            ecriture_date=lg.ecriture.date_ecriture.date().isoformat() if lg.ecriture else "",
            libelle=lg.libelle,
            debit=Decimal(str(lg.debit)),
            credit=Decimal(str(lg.credit)),
            solde=solde,
            lettre=lg.lettre,
        ))

    return schemas.PaginatedResponse[LigneNonLettreeResponse](
        data=result,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/lettrage", response_model=schemas.ApiResponse[LettrageResponse],
             status_code=status.HTTP_201_CREATED)
def creer_lettrage(
    data: LettrageCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """
    Assigne une lettre à un ensemble de LigneEcriture sur un même compte.
    La somme des débits doit égaler la somme des crédits.
    """
    if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == data.compte_id).first():
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_GENERAL_INTROUVABLE)

    if len(data.ligne_ids) < 2:
        raise HTTPException(status_code=400, detail=ErrorMsg.LE_LETTRAGE_REQUIERT_AU_MOINS_2_LIGNES)

    lignes = (
        db.query(models.LigneEcriture)
        .filter(
            models.LigneEcriture.id.in_(data.ligne_ids),
            models.LigneEcriture.compte_id == data.compte_id,
        )
        .all()
    )

    if len(lignes) != len(data.ligne_ids):
        raise HTTPException(status_code=404, detail=ErrorMsg.UNE_OU_PLUSIEURS_LIGNES_INTROUVABLES_SUR_CE_COMPTE)

    deja_lettrees = [lg for lg in lignes if lg.lettre is not None]
    if deja_lettrees:
        raise HTTPException(
            status_code=400,
            detail=f"Les lignes {[lg.id for lg in deja_lettrees]} sont déjà lettrées ({deja_lettrees[0].lettre})"
        )

    total_debit = sum(Decimal(str(lg.debit)) for lg in lignes)
    total_credit = sum(Decimal(str(lg.credit)) for lg in lignes)

    if abs(total_debit - total_credit) > Decimal("0.01"):
        raise HTTPException(
            status_code=400,
            detail=f"Le lettrage n'est pas équilibré : débit={total_debit} ≠ crédit={total_credit}"
        )

    lettre = _next_lettre(db, data.compte_id)
    now = datetime.now(timezone.utc)

    for lg in lignes:
        lg.lettre = lettre
        lg.date_lettrage = now

    db.commit()

    return schemas.ApiResponse(
        data=LettrageResponse(
            lettre=lettre,
            compte_id=data.compte_id,
            nb_lignes=len(lignes),
            total_debit=total_debit,
            total_credit=total_credit,
        ),
        message=f"Lettrage '{lettre}' créé avec succès ({len(lignes)} lignes)"
    )


@router.delete("/lettrage", response_model=schemas.ApiResponse[None])
def supprimer_lettrage(
    compte_id: int,
    lettre: str,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    """Supprime le lettrage d'un groupe de lignes (délettrage)."""
    lignes = (
        db.query(models.LigneEcriture)
        .filter(
            models.LigneEcriture.compte_id == compte_id,
            models.LigneEcriture.lettre == lettre.upper(),
        )
        .all()
    )
    if not lignes:
        raise HTTPException(status_code=404, detail=f"Aucune ligne lettrée '{lettre}' sur ce compte")

    for lg in lignes:
        lg.lettre = None
        lg.date_lettrage = None

    db.commit()
    return schemas.ApiResponse[None](message=f"Lettrage '{lettre}' supprimé ({len(lignes)} lignes délettrées)")
