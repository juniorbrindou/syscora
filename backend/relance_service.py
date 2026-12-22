"""Service relances clients — TICKET-127."""
import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
from services.solde_service import reste_du
import schemas
from audit_service import log_audit
from email_service import EmailSendError, send_email

logger = logging.getLogger(__name__)

NIVEAU_MAX = 3

def _montant_texte(db, valeur) -> str:
    from devise_service import decimales, resolve_devise, symbole
    from models import ParametresSociete

    devise = resolve_devise(db, db.query(ParametresSociete).filter(ParametresSociete.id == 1).first())
    return f"{float(valeur):.{decimales(devise)}f} {symbole(devise)}"


TEMPLATES_RELANCE: dict[int, dict[str, str]] = {
    1: {
        "objet": "Rappel amiable — Facture {numero} en attente de règlement",
        "corps": (
            "Madame, Monsieur,\n\n"
            "Sauf erreur de notre part, la facture {numero} d'un montant de {montant_ttc} "
            "arrivée à échéance le {date_echeance} reste en attente de règlement.\n\n"
            "Nous vous remercions de bien vouloir procéder à son règlement dans les meilleurs délais.\n\n"
            "Si votre paiement a été effectué entre-temps, veuillez ne pas tenir compte de ce rappel.\n\n"
            "Cordialement"
        ),
    },
    2: {
        "objet": "Relance — Facture {numero} — Règlement urgent requis",
        "corps": (
            "Madame, Monsieur,\n\n"
            "Malgré notre précédent rappel, la facture {numero} d'un montant de {montant_ttc} "
            "échue le {date_echeance} demeure impayée.\n\n"
            "Nous vous demandons de régulariser cette situation sous 8 jours.\n\n"
            "À défaut, nous nous réservons le droit d'engager une procédure de recouvrement.\n\n"
            "Cordialement"
        ),
    },
    3: {
        "objet": "Mise en demeure — Facture {numero} — Action requise sous 8 jours",
        "corps": (
            "Madame, Monsieur,\n\n"
            "Par la présente, nous vous mettons en demeure de régler la facture {numero} "
            "d'un montant de {montant_ttc}, échue le {date_echeance}.\n\n"
            "Sans règlement de votre part sous 8 jours à compter de la réception de ce courrier, "
            "nous engagerons une procédure de recouvrement contentieux.\n\n"
            "La présente mise en demeure fait courir les intérêts de retard prévus à l'article L441-10 "
            "du Code de commerce.\n\n"
            "Cordialement"
        ),
    },
}


def get_templates_relance(niveau: int) -> dict[str, str]:
    if niveau not in TEMPLATES_RELANCE:
        raise HTTPException(status_code=422, detail=f"Niveau de relance invalide : {niveau} (1 à {NIVEAU_MAX})")
    return TEMPLATES_RELANCE[niveau]


def _nb_relances(db: Session, facture_id: int) -> int:
    return (
        db.query(func.count(models.RelanceClient.id))
        .filter(
            models.RelanceClient.facture_id == facture_id,
            models.RelanceClient.statut == models.RelanceStatut.ENVOYEE,
        )
        .scalar()
        or 0
    )


def get_factures_a_relancer(db: Session, jours_retard: int = 0) -> list[schemas.FactureRetardInfo]:
    """Factures EMISE dont l'échéance est dépassée d'au moins `jours_retard` jours."""
    seuil = datetime.now(timezone.utc) - timedelta(days=jours_retard)
    factures = (
        db.query(models.Facture)
        .join(models.Tiers, models.Facture.tiers_id == models.Tiers.id)
        .filter(
            models.Facture.statut == "EMISE",
            models.Facture.type == "VENTE",
            models.Facture.date_echeance.isnot(None),
            models.Facture.date_echeance < seuil,
        )
        .order_by(models.Facture.date_echeance.asc())
        .all()
    )

    now = datetime.now(timezone.utc)
    result: list[schemas.FactureRetardInfo] = []
    for f in factures:
        reste = reste_du(db, f)
        if reste <= 0:
            continue
        echeance = f.date_echeance
        if echeance.tzinfo is None:
            echeance = echeance.replace(tzinfo=timezone.utc)
        result.append(schemas.FactureRetardInfo(
            facture_id=f.id,
            numero=f.numero,
            tiers_id=f.tiers_id,
            tiers_nom=f.tiers.raison_sociale if f.tiers else "",
            tiers_email=f.tiers.email if f.tiers else None,
            montant_ttc=reste,
            date_echeance=f.date_echeance,
            jours_retard=max((now - echeance).days, 0),
            nb_relances_anterieures=_nb_relances(db, f.id),
        ))
    return result


def envoyer_relance(
    db: Session,
    facture_id: int,
    niveau: int,
    email_destinataire: str | None,
    objet: str | None,
    corps: str | None,
    current_user: models.User,
    ip_address: str | None = None,
) -> models.RelanceClient:
    facture = db.query(models.Facture).filter(models.Facture.id == facture_id).first()
    if not facture:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    if facture.statut != "EMISE":
        raise HTTPException(status_code=400, detail="Seule une facture EMISE peut être relancée")

    if reste_du(db, facture) <= 0:
        raise HTTPException(status_code=400, detail="Rien à encaisser sur cette facture (réglée ou couverte par avoir)")

    niveau = min(max(niveau, 1), NIVEAU_MAX)

    tiers = facture.tiers
    email_dest = email_destinataire or (tiers.email if tiers else None)
    if not email_dest:
        raise HTTPException(
            status_code=422,
            detail="Aucun email destinataire : renseignez l'email du tiers ou fournissez email_destinataire",
        )

    template = TEMPLATES_RELANCE[niveau]
    contexte = {
        "numero": facture.numero,
        "montant_ttc": _montant_texte(db, reste_du(db, facture)),
        "date_echeance": facture.date_echeance.strftime("%d/%m/%Y") if facture.date_echeance else "—",
    }
    objet_final = objet or template["objet"].format(**contexte)
    corps_final = corps or template["corps"].format(**contexte)

    statut = models.RelanceStatut.ENVOYEE
    try:
        send_email(email_dest, objet_final, corps_final)
    except EmailSendError:
        logger.exception("Échec envoi relance facture %s à %s", facture.numero, email_dest)
        statut = models.RelanceStatut.ECHEC

    relance = models.RelanceClient(
        tiers_id=facture.tiers_id,
        facture_id=facture.id,
        niveau=niveau,
        canal=models.RelanceCanal.EMAIL,
        statut=statut,
        email_destinataire=email_dest,
        objet_email=objet_final,
        corps_email=corps_final,
        created_by_id=current_user.id,
    )
    db.add(relance)
    db.flush()

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="relance_client",
        resource_id=str(relance.id),
        details=f"Relance niveau {niveau} facture {facture.numero} → {email_dest} ({statut.value})",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(relance)
    return relance
