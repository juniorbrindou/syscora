from messages import ErrorMsg, SuccessMsg
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from database import get_db
from import_bancaire import ImportParseError, import_transactions, parse_csv, parse_mt940, parse_ofx
from matching_service import (
    DEFAULT_MONTANT_TOLERANCE,
    apply_rapprochement,
    compte_gl_cible,
    get_unmatched_lignes,
    get_unmatched_transactions,
    compute_suggestions,
    montant_coherent,
    run_auto_rapprochement,
    score_match,
)
from plan_compte_service import get_active_plan, get_compte
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Trésorerie"])

_IMPORT_EXTENSIONS = {
    "csv": (".csv",),
    "ofx": (".ofx",),
    "mt940": (".940", ".sta", ".txt"),
}

_MAX_IMPORT_FILE_SIZE = 10 * 1024 * 1024  # 10 Mo


async def _run_bank_import(
    compte_id: int,
    file: UploadFile,
    fmt: str,
    db: Session,
    current_user: models.User,
    http_request: Request,
) -> schemas.ApiResponse[dict]:
    if not db.query(models.CompteBancaire).filter(models.CompteBancaire.id == compte_id).first():
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_BANCAIRE_INTROUVABLE)

    filename = (file.filename or "").lower()
    allowed = _IMPORT_EXTENSIONS[fmt]
    if not any(filename.endswith(ext) for ext in allowed):
        raise HTTPException(
            status_code=400,
            detail=f"Le fichier doit être au format {', '.join(allowed)}",
        )

    content = await file.read(_MAX_IMPORT_FILE_SIZE + 1)
    if len(content) > _MAX_IMPORT_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=ErrorMsg.LE_FICHIER_DEPASSE_LA_TAILLE_MAXIMALE_AUTORISEE_10,
        )
    try:
        if fmt == "csv":
            rows = parse_csv(content, compte_id)
        elif fmt == "ofx":
            rows = parse_ofx(content)
        else:
            rows = parse_mt940(content)
    except ImportParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    stats = import_transactions(db, compte_id, rows)
    label = fmt.upper()
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="TransactionBancaire",
        resource_id=str(compte_id),
        details=f"Import {label} ({file.filename or 'fichier'}) — {stats['imported']} transaction(s), {stats['skipped']} doublon(s)",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse(
        data=stats,
        message=f"{stats['imported']} transactions importées, {stats['skipped']} doublons ignorés",
    )


# ── Schemas ───────────────────────────────────────────────────────────────────

class CompteBancaireCreate(BaseModel):
    code: str
    libelle: str
    iban: Optional[str] = None
    bic: Optional[str] = None
    compte_gl_id: int  # Lié au compte banque du plan actif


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


class RapprochementSuggestionsRequest(BaseModel):
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    montant_tolerance: Decimal = Field(default=DEFAULT_MONTANT_TOLERANCE, ge=0)


class RapprochementSuggestionItem(BaseModel):
    transaction_id: int
    ligne_ecriture_id: int
    score: float
    criteres: list[str]


class RapprochementSuggestionsResponse(BaseModel):
    suggestions: list[RapprochementSuggestionItem]
    unmatched_transactions: int
    unmatched_lignes: int


class RapprochementAutoRequest(BaseModel):
    score_min: float = Field(default=90.0, ge=0, le=100)
    dry_run: bool = False
    montant_tolerance: Decimal = Field(default=DEFAULT_MONTANT_TOLERANCE, ge=0)


class RapprochementAutoDetail(BaseModel):
    transaction_id: int
    ligne_ecriture_id: int
    score: float
    status: str


class RapprochementAutoResponse(BaseModel):
    matched: int
    skipped: int
    details: list[RapprochementAutoDetail]


# ── Comptes bancaires ─────────────────────────────────────────────────────────

@router.get("/comptes-bancaires", response_model=schemas.ApiResponse[list[CompteBancaireResponse]])
def list_comptes_bancaires(
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TRESORERIE_READ)),
):
    comptes = db.query(models.CompteBancaire).filter(models.CompteBancaire.is_active == True).all()
    return schemas.ApiResponse(data=[CompteBancaireResponse.model_validate(c) for c in comptes])


@router.post("/comptes-bancaires", response_model=schemas.ApiResponse[CompteBancaireResponse], status_code=status.HTTP_201_CREATED)
def create_compte_bancaire(
    data: CompteBancaireCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    if db.query(models.CompteBancaire).filter(models.CompteBancaire.code == data.code).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_CODE_COMPTE_BANCAIRE_EXISTE_DEJA)

    compte_gl = db.query(models.CompteGeneral).filter(models.CompteGeneral.id == data.compte_gl_id).first()
    if not compte_gl:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_GENERAL_INTROUVABLE)
    active_plan = get_active_plan(db)
    compte_banque_cfg = get_compte(
        db,
        models.PlanCompteRole.BANQUE,
        plan=active_plan,
        required=False,
    )
    if compte_banque_cfg and compte_gl.chart_of_accounts != compte_banque_cfg.chart_of_accounts:
        raise HTTPException(status_code=400, detail=ErrorMsg.LE_COMPTE_GL_DOIT_APPARTENIR_AU_PLAN_ACTIF)

    cb = models.CompteBancaire(**data.model_dump())
    db.add(cb)
    db.commit()
    db.refresh(cb)
    return schemas.ApiResponse(data=CompteBancaireResponse.model_validate(cb), message=SuccessMsg.COMPTE_BANCAIRE_CREE)


# ── Transactions bancaires ────────────────────────────────────────────────────

@router.get("/comptes-bancaires/{compte_id}/transactions", response_model=schemas.PaginatedResponse[TransactionBancaireResponse])
def list_transactions(
    compte_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    is_reconciled: bool = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TRESORERIE_READ)),
):
    if not db.query(models.CompteBancaire).filter(models.CompteBancaire.id == compte_id).first():
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_BANCAIRE_INTROUVABLE)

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
    http_request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    """
    Import de relevé bancaire au format CSV.
    Format attendu: date_operation,date_valeur,libelle,montant,sens
    Séparateur: ; ou ,
    """
    return await _run_bank_import(compte_id, file, "csv", db, current_user, http_request)


@router.post("/comptes-bancaires/{compte_id}/import-ofx", response_model=schemas.ApiResponse[dict])
async def import_ofx(
    compte_id: int,
    http_request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    """Import de relevé bancaire au format OFX (1.x SGML ou 2.x XML)."""
    return await _run_bank_import(compte_id, file, "ofx", db, current_user, http_request)


@router.post("/comptes-bancaires/{compte_id}/import-mt940", response_model=schemas.ApiResponse[dict])
async def import_mt940(
    compte_id: int,
    http_request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    """Import de relevé bancaire au format MT940 SWIFT."""
    return await _run_bank_import(compte_id, file, "mt940", db, current_user, http_request)


def _get_compte_bancaire(db: Session, compte_id: int) -> models.CompteBancaire:
    compte = db.query(models.CompteBancaire).filter(models.CompteBancaire.id == compte_id).first()
    if not compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_BANCAIRE_INTROUVABLE)
    return compte


@router.get("/comptes-bancaires/{compte_id}/rapprochement/a-rapprocher", response_model=schemas.ApiResponse[dict])
def elements_a_rapprocher(
    compte_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TRESORERIE_READ)),
):
    """Transactions et lignes GL non rapprochées (les plus récentes), pour le rapprochement manuel."""
    compte = _get_compte_bancaire(db, compte_id)
    txs = sorted(get_unmatched_transactions(db, compte.id), key=lambda t: str(t.date_operation), reverse=True)[:300]
    lignes = sorted(get_unmatched_lignes(db, compte_gl_cible(db, compte)), key=lambda r: r[1].date_ecriture, reverse=True)[:300]
    return schemas.ApiResponse(data={
        "transactions": [{"id": t.id, "date": str(t.date_operation)[:10], "libelle": t.libelle, "montant": str(t.montant), "sens": t.sens} for t in txs],
        "lignes": [{"id": lg.id, "date": ec.date_ecriture.date().isoformat(), "libelle": f"{ec.reference} {ec.libelle}",
                    "debit": str(lg.debit), "credit": str(lg.credit)} for lg, ec in lignes],
    })


@router.post(
    "/comptes-bancaires/{compte_id}/rapprochement/suggestions",
    response_model=schemas.ApiResponse[RapprochementSuggestionsResponse],
)
def rapprochement_suggestions(
    compte_id: int,
    data: RapprochementSuggestionsRequest,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.TRESORERIE_READ)),
):
    """Propose des rapprochements entre transactions et lignes GL banque."""
    compte = _get_compte_bancaire(db, compte_id)
    suggestions, unmatched_tx, unmatched_lg = compute_suggestions(
        db,
        compte,
        date_debut=data.date_debut,
        date_fin=data.date_fin,
        montant_tolerance=data.montant_tolerance,
    )
    return schemas.ApiResponse(
        data=RapprochementSuggestionsResponse(
            suggestions=[
                RapprochementSuggestionItem(
                    transaction_id=s.transaction_id,
                    ligne_ecriture_id=s.ligne_ecriture_id,
                    score=s.score,
                    criteres=s.criteres,
                )
                for s in suggestions
            ],
            unmatched_transactions=unmatched_tx,
            unmatched_lignes=unmatched_lg,
        )
    )


@router.post(
    "/comptes-bancaires/{compte_id}/rapprochement/auto",
    response_model=schemas.ApiResponse[RapprochementAutoResponse],
)
def rapprochement_auto(
    compte_id: int,
    data: RapprochementAutoRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    """Exécute le rapprochement automatique (score_min + montant exact)."""
    compte = _get_compte_bancaire(db, compte_id)
    matched, skipped, details = run_auto_rapprochement(
        db,
        compte,
        score_min=data.score_min,
        dry_run=data.dry_run,
        montant_tolerance=data.montant_tolerance,
        user_id=current_user.id,
    )
    if not data.dry_run and matched > 0:
        log_audit(
            db,
            user_id=current_user.id,
            action=models.ActionAudit.UPDATE,
            resource_type="RapprochementBancaire",
            resource_id=str(compte_id),
            details=f"Rapprochement auto — {matched} match(s), {skipped} ignoré(s)",
            ip_address=get_client_ip(http_request),
        )
        db.commit()
    return schemas.ApiResponse(
        data=RapprochementAutoResponse(
            matched=matched,
            skipped=skipped,
            details=[
                RapprochementAutoDetail(
                    transaction_id=d.transaction_id,
                    ligne_ecriture_id=d.ligne_ecriture_id,
                    score=d.score,
                    status=d.status,
                )
                for d in details
            ],
        ),
        message=f"{matched} rapprochement(s)" + (" (simulation)" if data.dry_run else ""),
    )


@router.patch("/transactions/{tx_id}/reconcilier", response_model=schemas.ApiResponse[None])
def reconcilier_transaction(
    tx_id: int,
    ligne_ecriture_id: int,
    http_request: Request,
    force: bool = Query(False),
    montant_tolerance: Decimal = Query(DEFAULT_MONTANT_TOLERANCE, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.TRESORERIE_WRITE)),
):
    """Rapproche manuellement une transaction bancaire avec une ligne GL banque."""
    tx = db.query(models.TransactionBancaire).filter(models.TransactionBancaire.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail=ErrorMsg.TRANSACTION_INTROUVABLE)
    if tx.is_reconciled or db.query(models.RapprochementBancaire).filter(
        models.RapprochementBancaire.transaction_id == tx_id
    ).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.TRANSACTION_DEJA_RAPPROCHEE)

    ligne = (
        db.query(models.LigneEcriture)
        .options(joinedload(models.LigneEcriture.ecriture))
        .filter(models.LigneEcriture.id == ligne_ecriture_id)
        .first()
    )
    if not ligne:
        raise HTTPException(status_code=404, detail=ErrorMsg.LIGNE_D_ECRITURE_INTROUVABLE)

    compte = tx.compte_bancaire or db.query(models.CompteBancaire).filter(
        models.CompteBancaire.id == tx.compte_bancaire_id
    ).first()
    if ligne.compte_id != compte_gl_cible(db, compte):
        raise HTTPException(
            status_code=400,
            detail=ErrorMsg.LA_LIGNE_GL_NE_CORRESPOND_PAS_AU_COMPTE,
        )

    if db.query(models.RapprochementBancaire).filter(
        models.RapprochementBancaire.ligne_ecriture_id == ligne_ecriture_id
    ).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.LIGNE_GL_DEJA_RAPPROCHEE)

    if not force and not montant_coherent(tx, ligne, montant_tolerance=montant_tolerance):
        raise HTTPException(
            status_code=400,
            detail=ErrorMsg.MONTANT_INCOHERENT_ENTRE_TRANSACTION_ET_LIGNE_GL_UTILISER,
        )

    score, _ = score_match(tx, ligne, ligne.ecriture, montant_tolerance=montant_tolerance)
    apply_rapprochement(
        db,
        tx,
        ligne,
        score=score,
        mode=models.ModeRapprochement.MANUEL,
        user_id=current_user.id,
    )
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="TransactionBancaire",
        resource_id=str(tx_id),
        details=f"Rapprochement manuel transaction {tx_id} ↔ ligne GL {ligne_ecriture_id}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.TRANSACTION_RAPPROCHEE_AVEC_SUCCES)
