from messages import ErrorMsg, SuccessMsg
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from services.reference_service import prochaine_reference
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
    return prochaine_reference(db, models.EcritureGrandLivre.reference, prefix, 4)


def _avec_annulation(db: Session, items: list) -> list[schemas.EcritureGLResponse]:
    """Réponses enrichies : référence de la contre-passation qui annule l'écriture, et marque des contre-passations elles-mêmes."""
    annulees: dict[str, str] = {}
    if items:
        marques = {f"Annulation de {e.reference}": e.reference for e in items}
        rows = db.query(models.EcritureGrandLivre.reference, models.EcritureGrandLivre.libelle).filter(
            or_(*[models.EcritureGrandLivre.libelle.like(f"{m}%") for m in marques])
        ).all()
        for ref, libelle in rows:
            for m, original in marques.items():
                if libelle.startswith(m):
                    annulees[original] = ref
    origines: dict[int, str] = {}
    ids = [e.id for e in items]
    if ids:
        for modele, nom in _DOCUMENTS_SOURCES:
            for (eid,) in db.query(modele.ecriture_gl_id).filter(modele.ecriture_gl_id.in_(ids)).all():
                origines.setdefault(eid, nom)
    out = []
    for e in items:
        r = schemas.EcritureGLResponse.model_validate(e)
        r.annulee_par = annulees.get(e.reference)
        r.est_annulation = e.libelle.startswith("Annulation de ")
        r.origine = origines.get(e.id)
        out.append(r)
    return out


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
        .order_by(models.EcritureGrandLivre.date_ecriture.desc(), models.EcritureGrandLivre.id.desc())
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
        data=_avec_annulation(db, items),
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/grand-livre", response_model=schemas.ApiResponse[schemas.EcritureGLResponse], status_code=status.HTTP_201_CREATED)
def create_ecriture_gl(
    data: schemas.EcritureGLCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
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


_DOCUMENTS_SOURCES = (
    (models.Facture, "une facture"),
    (models.Avoir, "un avoir"),
    (models.Paiement, "un paiement"),
    (models.TransactionBancaire, "un rapprochement bancaire"),
)


def _document_lie(db: Session, ecriture_id: int) -> str | None:
    """Nom du document (facture, avoir, paiement, rapprochement) qui a généré l'écriture, sinon None."""
    for modele, nom in _DOCUMENTS_SOURCES:
        if db.query(modele.id).filter(modele.ecriture_gl_id == ecriture_id).first():
            return nom
    return None


def _assert_modifiable(db: Session, ecriture: models.EcritureGrandLivre) -> None:
    if ecriture.is_locked:
        raise HTTPException(status_code=400, detail=ErrorMsg.CETTE_ECRITURE_EST_VERROUILLEE_PERIODE_CLOTUREE)
    if ecriture.libelle.startswith("Annulation de ") or db.query(models.EcritureGrandLivre.id).filter(
        models.EcritureGrandLivre.libelle.like(f"Annulation de {ecriture.reference} %")
    ).first():
        raise HTTPException(status_code=400, detail="Une écriture annulée ou de contre-passation ne se modifie ni ne se supprime.")
    lie = _document_lie(db, ecriture.id)
    if lie:
        raise HTTPException(
            status_code=400,
            detail=f"Cette écriture a été générée par {lie} : modifiez ou annulez le document d'origine.",
        )
    if any(l.lettre for l in ecriture.lignes):
        raise HTTPException(status_code=400, detail="Cette écriture est lettrée : délettrez-la d'abord.")


def _charger_ecriture(db: Session, ecriture_id: int) -> models.EcritureGrandLivre:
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
    return ecriture


def _valider_contenu(db: Session, data: schemas.EcritureGLCreate) -> models.Journal:
    journal = db.query(models.Journal).filter(models.Journal.id == data.journal_id, models.Journal.is_active == True).first()
    if not journal:
        raise HTTPException(status_code=404, detail=ErrorMsg.JOURNAL_INTROUVABLE_OU_INACTIF)
    assert_date_ecriture_autorisee(db, data.date_ecriture)
    assert_lignes_plan_actif(db, [ligne.compte_id for ligne in data.lignes], get_active_plan(db))
    for ligne in data.lignes:
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.id == ligne.compte_id, models.CompteGeneral.is_active == True).first():
            raise HTTPException(status_code=404, detail=f"Compte général {ligne.compte_id} introuvable ou inactif")
    return journal


@router.put("/grand-livre/{ecriture_id}", response_model=schemas.ApiResponse[schemas.EcritureGLResponse])
def update_ecriture_gl(
    ecriture_id: int,
    data: schemas.EcritureGLCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    """Modifie une écriture manuelle non verrouillée, non lettrée et non issue d'un document."""
    ecriture = _charger_ecriture(db, ecriture_id)
    _assert_modifiable(db, ecriture)
    assert_date_ecriture_autorisee(db, ecriture.date_ecriture)
    _valider_contenu(db, data)

    ecriture.date_ecriture = data.date_ecriture
    ecriture.libelle = data.libelle
    ecriture.journal_id = data.journal_id
    for ancienne in list(ecriture.lignes):
        db.delete(ancienne)
    db.flush()
    for l in data.lignes:
        db.add(models.LigneEcriture(
            ecriture_id=ecriture.id, compte_id=l.compte_id, libelle=l.libelle, debit=l.debit, credit=l.credit,
        ))
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="EcritureGrandLivre",
        resource_id=str(ecriture_id),
        details=f"Modification écriture {ecriture.reference}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.expire_all()
    return schemas.ApiResponse(
        data=schemas.EcritureGLResponse.model_validate(_charger_ecriture(db, ecriture_id)),
        message="Écriture modifiée avec succès",
    )


@router.post("/grand-livre/{ecriture_id}/annuler", response_model=schemas.ApiResponse[schemas.EcritureGLResponse], status_code=status.HTTP_201_CREATED)
def annuler_ecriture_gl(
    ecriture_id: int,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.GRAND_LIVRE_WRITE)),
):
    """Annule une écriture par contre-passation : écriture inverse datée d'aujourd'hui, l'original est conservé."""
    ecriture = _charger_ecriture(db, ecriture_id)
    lie = _document_lie(db, ecriture.id)
    if lie:
        raise HTTPException(
            status_code=400,
            detail=f"Cette écriture a été générée par {lie} : annulez le document d'origine.",
        )
    marque = f"Annulation de {ecriture.reference}"
    if db.query(models.EcritureGrandLivre.id).filter(models.EcritureGrandLivre.libelle.like(f"{marque}%")).first():
        raise HTTPException(status_code=400, detail="Cette écriture est déjà annulée.")
    if ecriture.libelle.startswith("Annulation de "):
        raise HTTPException(status_code=400, detail="Une écriture d'annulation ne peut pas être annulée.")

    maintenant = datetime.now(timezone.utc)
    assert_date_ecriture_autorisee(db, maintenant)
    inverse = models.EcritureGrandLivre(
        reference=_next_reference(db, ecriture.journal.code, maintenant),
        date_ecriture=maintenant,
        libelle=f"{marque} — {ecriture.libelle}",
        journal_id=ecriture.journal_id,
        user_id=current_user.id,
    )
    db.add(inverse)
    db.flush()
    for l in ecriture.lignes:
        db.add(models.LigneEcriture(
            ecriture_id=inverse.id, compte_id=l.compte_id, libelle=l.libelle, debit=l.credit, credit=l.debit,
        ))
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="EcritureGrandLivre",
        resource_id=str(inverse.id),
        details=f"Annulation de {ecriture.reference} par {inverse.reference}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse(
        data=schemas.EcritureGLResponse.model_validate(_charger_ecriture(db, inverse.id)),
        message=f"Écriture annulée par contre-passation ({inverse.reference})",
    )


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
    lie = _document_lie(db, ecriture_id)
    if lie:
        raise HTTPException(
            status_code=400,
            detail=f"Cette écriture a été générée par {lie} : annulez le document d'origine.",
        )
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
