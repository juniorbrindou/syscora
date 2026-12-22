"""Validation des dates d'écriture par rapport aux périodes comptables."""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

import models


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def periode_bounds(periode: models.PeriodeComptable) -> tuple[datetime, datetime]:
    """
    Bornes [début inclus, fin exclusif) alignées sur router_periodes.cloturer_periode.
    """
    debut = datetime(periode.exercice, periode.mois_debut, 1, tzinfo=timezone.utc)
    if periode.mois_fin == 12:
        fin = datetime(periode.exercice, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
    else:
        fin = datetime(periode.exercice, periode.mois_fin + 1, 1, tzinfo=timezone.utc)
    return debut, fin


def date_in_periode(dt: datetime, periode: models.PeriodeComptable) -> bool:
    dt = _ensure_utc(dt)
    debut, fin = periode_bounds(periode)
    return debut <= dt < fin


def find_closed_periode_for_date(db: Session, dt: datetime) -> models.PeriodeComptable | None:
    dt = _ensure_utc(dt)
    periodes = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.is_closed == True).all()
    for periode in periodes:
        if date_in_periode(dt, periode):
            return periode
    return None


def assert_date_ecriture_autorisee(db: Session, date_ecriture: datetime) -> None:
    """Refuse la saisie si la date tombe dans une période ou un exercice clôturé."""
    dt = _ensure_utc(date_ecriture)
    if dt > datetime.now(timezone.utc) + timedelta(days=366):
        raise HTTPException(status_code=400, detail="Date trop lointaine : une écriture ne peut pas être datée à plus d'un an.")
    exercice_clos = (
        db.query(models.ExerciceComptable)
        .filter(
            models.ExerciceComptable.statut == models.ExerciceStatut.CLOS,
            models.ExerciceComptable.date_debut <= dt,
            models.ExerciceComptable.date_fin >= dt,
        )
        .first()
    )
    if exercice_clos:
        raise HTTPException(
            status_code=400,
            detail=f"L'exercice {exercice_clos.annee} est clos : aucune écriture n'est possible à cette date",
        )
    periode = find_closed_periode_for_date(db, date_ecriture)
    if periode:
        raise HTTPException(
            status_code=400,
            detail=f"La période comptable « {periode.libelle} » est clôturée pour cette date",
        )


def find_closed_later_periode(db: Session, periode: models.PeriodeComptable) -> models.PeriodeComptable | None:
    """Retourne une période ultérieure clôturée du même exercice, s'il y en a une."""
    return (
        db.query(models.PeriodeComptable)
        .filter(
            models.PeriodeComptable.exercice == periode.exercice,
            models.PeriodeComptable.mois_debut > periode.mois_fin,
            models.PeriodeComptable.is_closed == True,
        )
        .first()
    )


def unlock_ecritures_periode(db: Session, periode: models.PeriodeComptable) -> int:
    """Déverrouille les écritures GL verrouillées dans la plage de la période (inverse de clôture)."""
    debut, fin = periode_bounds(periode)
    ecritures = (
        db.query(models.EcritureGrandLivre)
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture < fin,
            models.EcritureGrandLivre.is_locked == True,
        )
        .all()
    )
    for ecriture in ecritures:
        ecriture.is_locked = False
    return len(ecritures)
