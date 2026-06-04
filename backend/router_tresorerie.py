import csv
import io
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from auth import get_current_user, require_admin
from database import get_db

router = APIRouter(tags=["Trésorerie"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CompteBancaireCreate(BaseModel):
    code: str
    libelle: str
    iban: Optional[str] = None
    bic: Optional[str] = None
    compte_gl_id: int  # Lié à un compte 512xxx du grand livre


class CompteBancaireResponse(BaseModel):
    id: int
    code: str
    libelle: str
    iban: Optional[str]
    bic: Optional[str]
    compte_gl_id: int
    is_active: bool
    compte_gl: Optional[schemas.CompteGeneralResponse] = None

    model_config = {"from_attributes": True}


class TransactionBancaireResponse(BaseModel):
    id: int
    compte_bancaire_id: int
    date_operation: str
    date_valeur: Optional[str]
    libelle: str
    montant: Decimal
    sens: str
    reference_banque: Optional[str]
    is_reconciled: bool
    ecriture_gl_id: Optional[int]

    model_config = {"from_attributes": True}


# ── Comptes bancaires ─────────────────────────────────────────────────────────

@router.get("/comptes-bancaires", response_model=schemas.ApiResponse[list[CompteBancaireResponse]])
def list_comptes_bancaires(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    comptes = db.query(models.CompteBancaire).filter(models.CompteBancaire.is_active == True).all()
    return schemas.ApiResponse(data=[CompteBancaireResponse.model_validate(c) for c in comptes])


@router.post("/comptes-bancaires", response_model=schemas.ApiResponse[CompteBancaireResponse], status_code=status.HTTP_201_CREATED)
def create_compte_bancaire(
    data: CompteBancaireCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if db.query(models.CompteBancaire).filter(models.CompteBancaire.code == data.code).first():
        raise HTTPException(status_code=400, detail="Ce code compte bancaire existe déjà")

    compte_gl = db.query(models.CompteGeneral).filter(models.CompteGeneral.id == data.compte_gl_id).first()
    if not compte_gl:
        raise HTTPException(status_code=404, detail="Compte général introuvable")
    if not compte_gl.numero.startswith("5"):
        raise HTTPException(status_code=400, detail="Le compte GL doit être un compte de classe 5 (financier)")

    cb = models.CompteBancaire(**data.model_dump())
    db.add(cb)
    db.commit()
    db.refresh(cb)
    return schemas.ApiResponse(data=CompteBancaireResponse.model_validate(cb), message="Compte bancaire créé")


# ── Transactions bancaires ────────────────────────────────────────────────────

@router.get("/comptes-bancaires/{compte_id}/transactions", response_model=schemas.PaginatedResponse[TransactionBancaireResponse])
def list_transactions(
    compte_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    is_reconciled: bool = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    if not db.query(models.CompteBancaire).filter(models.CompteBancaire.id == compte_id).first():
        raise HTTPException(status_code=404, detail="Compte bancaire introuvable")

    q = (
        db.query(models.TransactionBancaire)
        .filter(models.TransactionBancaire.compte_bancaire_id == compte_id)
        .order_by(models.TransactionBancaire.date_operation.desc())
    )
    if is_reconciled is not None:
        q = q.filter(models.TransactionBancaire.is_reconciled == is_reconciled)

    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[TransactionBancaireResponse](
        data=[TransactionBancaireResponse.model_validate(t) for t in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/comptes-bancaires/{compte_id}/import-csv", response_model=schemas.ApiResponse[dict])
async def import_csv(
    compte_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Import de relevé bancaire au format CSV.
    Format attendu: date_operation,date_valeur,libelle,montant,sens
    Séparateur: ; ou ,
    """
    if not db.query(models.CompteBancaire).filter(models.CompteBancaire.id == compte_id).first():
        raise HTTPException(status_code=404, detail="Compte bancaire introuvable")

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Le fichier doit être au format CSV")

    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text), delimiter=None)
    # Auto-detect delimiter
    sample = text[:2000]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    imported = 0
    skipped = 0
    errors = []

    for i, row in enumerate(reader, start=2):
        try:
            ref = row.get("reference_banque", "").strip() or f"IMP-{compte_id}-{i}"
            if db.query(models.TransactionBancaire).filter(
                models.TransactionBancaire.reference_banque == ref,
                models.TransactionBancaire.compte_bancaire_id == compte_id,
            ).first():
                skipped += 1
                continue

            montant_raw = row.get("montant", "0").replace(",", ".").replace(" ", "").replace("\xa0", "")
            montant = abs(Decimal(montant_raw))
            sens_raw = row.get("sens", "").strip().upper()
            if sens_raw not in ("DEBIT", "CREDIT"):
                sens_raw = "DEBIT" if Decimal(montant_raw) < 0 else "CREDIT"

            tx = models.TransactionBancaire(
                compte_bancaire_id=compte_id,
                date_operation=row.get("date_operation", "").strip(),
                date_valeur=row.get("date_valeur", "").strip() or None,
                libelle=row.get("libelle", "").strip()[:500],
                montant=montant,
                sens=sens_raw,
                reference_banque=ref,
            )
            db.add(tx)
            imported += 1
        except Exception as e:
            errors.append(f"Ligne {i}: {e}")

    db.commit()
    return schemas.ApiResponse(data={
        "imported": imported,
        "skipped": skipped,
        "errors": errors[:10],
    }, message=f"{imported} transactions importées, {skipped} doublons ignorés")


@router.patch("/transactions/{tx_id}/reconcilier", response_model=schemas.ApiResponse[None])
def reconcilier_transaction(
    tx_id: int,
    ecriture_gl_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """Rapproche une transaction bancaire avec une écriture GL."""
    tx = db.query(models.TransactionBancaire).filter(models.TransactionBancaire.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction introuvable")
    if tx.is_reconciled:
        raise HTTPException(status_code=400, detail="Transaction déjà rapprochée")

    ecriture = db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.id == ecriture_gl_id).first()
    if not ecriture:
        raise HTTPException(status_code=404, detail="Écriture GL introuvable")

    tx.is_reconciled = True
    tx.ecriture_gl_id = ecriture_gl_id
    db.commit()
    return schemas.ApiResponse[None](message="Transaction rapprochée avec succès")
