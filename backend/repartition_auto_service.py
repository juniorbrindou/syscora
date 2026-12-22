"""Moteur de répartition analytique automatique (Epic 4)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

import models
from periode_service import find_closed_periode_for_date


@dataclass
class LignePreview:
    axe_id: int
    section_id: int | None
    pourcentage: Decimal
    montant_reparti: Decimal
    axe_code: str | None = None
    section_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "axe_id": self.axe_id,
            "section_id": self.section_id,
            "pourcentage": float(self.pourcentage),
            "montant_reparti": float(self.montant_reparti),
            "axe_code": self.axe_code,
            "section_code": self.section_code,
        }


@dataclass
class EcriturePreview:
    ecriture_id: int
    reference: str
    libelle: str
    montant: Decimal
    lignes: list[LignePreview] = field(default_factory=list)
    skipped: bool = False
    skip_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ecriture_id": self.ecriture_id,
            "reference": self.reference,
            "libelle": self.libelle,
            "montant": float(self.montant),
            "lignes": [l.to_dict() for l in self.lignes],
            "skipped": self.skipped,
            "skip_reason": self.skip_reason,
        }


@dataclass
class BatchResult:
    nb_cibles: int = 0
    nb_traitees: int = 0
    nb_ignorees: int = 0
    montant_total: Decimal = Decimal("0")
    previews: list[EcriturePreview] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _decimal(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def apply_rounding(lignes: list[LignePreview], montant_total: Decimal) -> None:
    if not lignes:
        return
    total = sum(l.montant_reparti for l in lignes)
    diff = _decimal(montant_total) - _decimal(total)
    if diff != 0:
        lignes[-1].montant_reparti = _decimal(lignes[-1].montant_reparti + diff)


def validate_regle_lignes(regle: models.RegleRepartition) -> None:
    if not regle.lignes:
        raise HTTPException(status_code=400, detail="La règle doit contenir au moins une ligne")
    if regle.type_cle == models.TypeCleRepartition.FIXE:
        total = sum(Decimal(str(l.pourcentage or 0)) for l in regle.lignes)
        if abs(total - Decimal("100")) > Decimal("0.01"):
            raise HTTPException(
                status_code=400,
                detail=f"Somme des pourcentages = {total} % (attendu 100 %)",
            )
    elif regle.type_cle == models.TypeCleRepartition.PROPORTIONNEL_SECTION:
        total_poids = sum(Decimal(str(l.poids or 0)) for l in regle.lignes)
        if total_poids <= 0:
            raise HTTPException(status_code=400, detail="Somme des poids doit être > 0")


def compute_lignes_fixe(regle: models.RegleRepartition, montant: Decimal) -> list[LignePreview]:
    lignes: list[LignePreview] = []
    for rl in regle.lignes:
        pct = Decimal(str(rl.pourcentage))
        amt = _decimal(montant * pct / Decimal("100"))
        lignes.append(
            LignePreview(
                axe_id=rl.axe_id,
                section_id=rl.section_id,
                pourcentage=pct,
                montant_reparti=amt,
                axe_code=rl.axe.code if rl.axe else None,
                section_code=rl.section.code if rl.section else None,
            )
        )
    apply_rounding(lignes, montant)
    return lignes


def compute_lignes_proportionnel(regle: models.RegleRepartition, montant: Decimal) -> list[LignePreview]:
    total_poids = sum(Decimal(str(l.poids or 0)) for l in regle.lignes)
    lignes: list[LignePreview] = []
    for rl in regle.lignes:
        poids = Decimal(str(rl.poids or 0))
        pct = (poids / total_poids * Decimal("100")).quantize(Decimal("0.01"))
        amt = _decimal(montant * poids / total_poids)
        lignes.append(
            LignePreview(
                axe_id=rl.axe_id,
                section_id=rl.section_id,
                pourcentage=pct,
                montant_reparti=amt,
                axe_code=rl.axe.code if rl.axe else None,
                section_code=rl.section.code if rl.section else None,
            )
        )
    apply_rounding(lignes, montant)
    return lignes


def compute_lignes(regle: models.RegleRepartition, montant: Decimal) -> list[LignePreview]:
    validate_regle_lignes(regle)
    if regle.type_cle == models.TypeCleRepartition.FIXE:
        return compute_lignes_fixe(regle, montant)
    return compute_lignes_proportionnel(regle, montant)


def select_ecritures_sources(
    db: Session,
    regle: models.RegleRepartition,
    date_debut: datetime | None = None,
    date_fin: datetime | None = None,
) -> list[models.EcritureAnalytique]:
    repartition_ids = db.query(models.RepartitionAnalytique.ecriture_id)
    q = (
        db.query(models.EcritureAnalytique)
        .join(models.CompteAnalytique, models.EcritureAnalytique.compte_id == models.CompteAnalytique.id)
        .filter(~models.EcritureAnalytique.id.in_(repartition_ids))
    )
    prefix = (regle.compte_prefix or "6").strip()
    if prefix:
        q = q.filter(models.CompteAnalytique.code.startswith(prefix))
    if date_debut:
        q = q.filter(models.EcritureAnalytique.date_ecriture >= date_debut)
    if date_fin:
        q = q.filter(models.EcritureAnalytique.date_ecriture <= date_fin)
    return q.order_by(models.EcritureAnalytique.date_ecriture).all()


def ecarter_periodes_closes(ecritures: list[models.EcritureAnalytique], db: Session) -> tuple[list, list[str]]:
    """Les écritures d'une période clôturée sont laissées de côté (et signalées) ; les autres restent traitables."""
    ouvertes, closes = [], {}
    for ecriture in ecritures:
        periode = find_closed_periode_for_date(db, ecriture.date_ecriture)
        if periode:
            closes[periode.libelle] = closes.get(periode.libelle, 0) + 1
        else:
            ouvertes.append(ecriture)
    return ouvertes, [f"{n} écriture(s) ignorée(s) : période « {libelle} » clôturée" for libelle, n in closes.items()]


def load_regle(db: Session, regle_id: int) -> models.RegleRepartition:
    regle = (
        db.query(models.RegleRepartition)
        .options(
            joinedload(models.RegleRepartition.lignes).joinedload(models.RegleRepartitionLigne.axe),
            joinedload(models.RegleRepartition.lignes).joinedload(models.RegleRepartitionLigne.section),
        )
        .filter(models.RegleRepartition.id == regle_id)
        .first()
    )
    if not regle:
        raise HTTPException(status_code=404, detail="Règle introuvable")
    if not regle.is_active:
        raise HTTPException(status_code=400, detail="Règle inactive")
    return regle


def simulate(
    db: Session,
    regle_id: int,
    *,
    date_debut: datetime | None = None,
    date_fin: datetime | None = None,
) -> BatchResult:
    regle = load_regle(db, regle_id)
    ecritures = select_ecritures_sources(db, regle, date_debut, date_fin)
    toutes = ecritures
    ecritures, closes = ecarter_periodes_closes(ecritures, db)

    result = BatchResult(nb_cibles=len(ecritures), warnings=list(closes))
    for ecriture in ecritures:
        montant = _decimal(ecriture.montant)
        preview = EcriturePreview(
            ecriture_id=ecriture.id,
            reference=ecriture.reference,
            libelle=ecriture.libelle,
            montant=montant,
            lignes=compute_lignes(regle, montant),
        )
        result.previews.append(preview)
        result.nb_traitees += 1
        result.montant_total += montant
    if not toutes:
        result.warnings.extend(_diagnostic_aucune_ecriture(db, regle, date_debut, date_fin))
    return result


def _diagnostic_aucune_ecriture(db: Session, regle: models.RegleRepartition, date_debut, date_fin) -> list[str]:
    """Explique pourquoi rien n'est éligible : préfixe sans compte analytique, déjà ventilées, ou hors période."""
    prefix = (regle.compte_prefix or "6").strip()
    base = db.query(models.EcritureAnalytique).join(
        models.CompteAnalytique, models.EcritureAnalytique.compte_id == models.CompteAnalytique.id)
    if prefix:
        base = base.filter(models.CompteAnalytique.code.startswith(prefix))
    if not db.query(models.CompteAnalytique.id).filter(models.CompteAnalytique.code.startswith(prefix)).first():
        return [f"Aucun compte analytique ne commence par « {prefix} » : la règle vise le code des comptes analytiques, pas le plan comptable."]
    total = base.count()
    if total == 0:
        return [f"Aucune écriture analytique sur les comptes commençant par « {prefix} »."]
    deja = base.filter(models.EcritureAnalytique.id.in_(db.query(models.RepartitionAnalytique.ecriture_id))).count()
    msgs = []
    if deja:
        msgs.append(f"{deja} écriture(s) sur « {prefix} » sont déjà ventilées.")
    if total - deja:
        msgs.append(f"{total - deja} écriture(s) non ventilées existent sur « {prefix} » mais hors de la période choisie.")
    return msgs


def _persist_repartition(
    db: Session,
    ecriture: models.EcritureAnalytique,
    lignes: list[LignePreview],
) -> models.RepartitionAnalytique:
    existing = (
        db.query(models.RepartitionAnalytique)
        .filter(models.RepartitionAnalytique.ecriture_id == ecriture.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail=f"Répartition déjà existante pour {ecriture.reference}")

    repartition = models.RepartitionAnalytique(ecriture_id=ecriture.id)
    db.add(repartition)
    db.flush()
    for ligne in lignes:
        db.add(
            models.RepartitionLigne(
                repartition_id=repartition.id,
                axe_id=ligne.axe_id,
                section_id=ligne.section_id,
                pourcentage=ligne.pourcentage,
                montant_reparti=ligne.montant_reparti,
            )
        )
    return repartition


def execute(
    db: Session,
    regle_id: int,
    user_id: int,
    *,
    date_debut: datetime | None = None,
    date_fin: datetime | None = None,
) -> tuple[models.ExecutionRepartition, BatchResult]:
    regle = load_regle(db, regle_id)
    ecritures = select_ecritures_sources(db, regle, date_debut, date_fin)
    ecritures, closes = ecarter_periodes_closes(ecritures, db)

    batch = BatchResult(nb_cibles=len(ecritures), warnings=list(closes))
    execution = models.ExecutionRepartition(
        regle_id=regle.id,
        mode=models.ModeExecutionRepartition.EXECUTION,
        date_debut=date_debut,
        date_fin=date_fin,
        nb_cibles=len(ecritures),
        executed_by=user_id,
        executed_at=datetime.now(timezone.utc),
    )
    db.add(execution)
    db.flush()

    for ecriture in ecritures:
        montant = _decimal(ecriture.montant)
        try:
            lignes = compute_lignes(regle, montant)
            repartition = _persist_repartition(db, ecriture, lignes)
            preview = EcriturePreview(
                ecriture_id=ecriture.id,
                reference=ecriture.reference,
                libelle=ecriture.libelle,
                montant=montant,
                lignes=lignes,
            )
            db.add(
                models.ExecutionRepartitionLigne(
                    execution_id=execution.id,
                    ecriture_source_id=ecriture.id,
                    repartition_id=repartition.id,
                    montant_source=montant,
                    detail=json.dumps(preview.to_dict()),
                )
            )
            batch.previews.append(preview)
            batch.nb_traitees += 1
            batch.montant_total += montant
        except HTTPException as exc:
            batch.nb_ignorees += 1
            batch.warnings.append(f"{ecriture.reference}: {exc.detail}")
            preview = EcriturePreview(
                ecriture_id=ecriture.id,
                reference=ecriture.reference,
                libelle=ecriture.libelle,
                montant=montant,
                skipped=True,
                skip_reason=str(exc.detail),
            )
            batch.previews.append(preview)

    execution.nb_traitees = batch.nb_traitees
    execution.nb_ignorees = batch.nb_ignorees
    execution.montant_total = batch.montant_total
    execution.warnings = json.dumps(batch.warnings) if batch.warnings else None
    return execution, batch
