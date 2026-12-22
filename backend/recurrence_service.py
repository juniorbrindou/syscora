"""Service de génération des factures récurrentes (Epic 7 — TICKET-161/162).

Le calcul des échéances et la génération sont partagés entre l'API
(`POST /factures-recurrentes/{id}/generer`) et le job planifié quotidien.
Le job batch est protégé par un advisory lock PostgreSQL : sous gunicorn
multi-workers, un seul worker exécute la génération.
"""
from __future__ import annotations

import logging
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload

import models
from devise_service import arrondir

logger = logging.getLogger(__name__)

ADVISORY_LOCK_KEY = 0x5C0AA7

PERIODE_MOIS: dict[models.PeriodiciteRecurrence, int] = {
    models.PeriodiciteRecurrence.MENSUELLE: 1,
    models.PeriodiciteRecurrence.TRIMESTRIELLE: 3,
    models.PeriodiciteRecurrence.SEMESTRIELLE: 6,
    models.PeriodiciteRecurrence.ANNUELLE: 12,
}


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _add_months(dt: datetime, months: int, jour: int) -> datetime:
    total = dt.year * 12 + (dt.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    day = min(jour, monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def premiere_emission(
    date_debut: datetime,
    jour_emission: int,
    periodicite: models.PeriodiciteRecurrence,
) -> datetime:
    """Première occurrence au jour_emission, égale ou postérieure à date_debut."""
    date_debut = _as_utc(date_debut)
    candidate = _add_months(date_debut, 0, jour_emission)
    if candidate < date_debut:
        candidate = _add_months(date_debut, PERIODE_MOIS[periodicite], jour_emission)
    return candidate


def emission_suivante(
    courante: datetime,
    jour_emission: int,
    periodicite: models.PeriodiciteRecurrence,
) -> datetime:
    return _add_months(_as_utc(courante), PERIODE_MOIS[periodicite], jour_emission)


def _recaler_apres(
    courante: datetime,
    jour_emission: int,
    periodicite: models.PeriodiciteRecurrence,
    apres: datetime,
) -> datetime:
    """Avance l'échéance jusqu'à dépasser `apres` (rattrapage sans rafale)."""
    suivante = emission_suivante(courante, jour_emission, periodicite)
    while suivante <= apres:
        suivante = emission_suivante(suivante, jour_emission, periodicite)
    return suivante


def generer_pour_modele(db: Session, modele: models.FactureRecurrente) -> models.Facture:
    """Génère une facture BROUILLON depuis un modèle et avance prochaine_emission."""
    from routers.facturation.factures import _next_numero

    now = datetime.now(timezone.utc)
    date_facture = now

    total_ht = Decimal("0")
    total_tva = Decimal("0")
    lignes_data = []
    for ligne in modele.lignes:
        taux = Decimal(str(ligne.taux_tva.taux)) if ligne.taux_tva else Decimal("0")
        ht = arrondir(db, ligne.quantite * ligne.prix_unitaire_ht)
        tva_montant = arrondir(db, ht * taux / 100)
        total_ht += ht
        total_tva += tva_montant
        lignes_data.append((ligne, ht, tva_montant))

    facture = models.Facture(
        numero=_next_numero(db, "VENTE", date_facture),
        type="VENTE",
        statut="BROUILLON",
        tiers_id=modele.tiers_id,
        date_facture=date_facture,
        date_echeance=date_facture + timedelta(days=modele.echeance_jours),
        reference_externe=f"REC-{modele.id}",
        notes=modele.notes,
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ht + total_tva,
        facture_recurrente_id=modele.id,
        user_id=modele.user_id,
    )
    db.add(facture)
    db.flush()
    for ligne, ht, tva_montant in lignes_data:
        db.add(models.LigneFacture(
            facture_id=facture.id,
            designation=ligne.designation,
            quantite=ligne.quantite,
            prix_unitaire_ht=ligne.prix_unitaire_ht,
            montant_ht=ht,
            montant_tva=tva_montant,
            montant_ttc=ht + tva_montant,
            taux_tva_id=ligne.taux_tva_id,
        ))

    modele.nb_factures_generees += 1
    modele.prochaine_emission = _recaler_apres(
        modele.prochaine_emission, modele.jour_emission, modele.periodicite, now
    )
    if modele.date_fin is not None and _as_utc(modele.prochaine_emission) > _as_utc(modele.date_fin):
        modele.is_active = False

    logger.info(
        "Facture récurrente générée : modèle=%s facture=%s prochaine=%s",
        modele.id, facture.numero, modele.prochaine_emission,
    )
    return facture


def generer_factures_dues(db: Session) -> list[models.Facture]:
    """Génère les factures de tous les modèles actifs arrivés à échéance."""
    now = datetime.now(timezone.utc)
    cutoff = now.replace(tzinfo=None) if db.bind.dialect.name == "sqlite" else now
    modeles = (
        db.query(models.FactureRecurrente)
        .options(
            joinedload(models.FactureRecurrente.lignes)
            .joinedload(models.LigneFactureRecurrente.taux_tva)
        )
        .filter(
            models.FactureRecurrente.is_active == True,
            models.FactureRecurrente.prochaine_emission <= cutoff,
        )
        .all()
    )
    factures: list[models.Facture] = []
    for modele in modeles:
        if modele.date_fin is not None and _as_utc(modele.prochaine_emission) > _as_utc(modele.date_fin):
            modele.is_active = False
            continue
        factures.append(generer_pour_modele(db, modele))
    db.commit()
    return factures


def run_scheduled_generation() -> None:
    """Job quotidien : génère les factures dues, sous advisory lock PostgreSQL.

    En multi-tenant, itère sur chaque base du registre ; en mono-tenant (dev),
    traite la base DATABASE_URL.
    """
    from database import _fallback_engine as engine

    if engine.dialect.name == "postgresql":
        with engine.connect() as conn:
            acquired = conn.execute(
                text("SELECT pg_try_advisory_lock(:k)"), {"k": ADVISORY_LOCK_KEY}
            ).scalar()
            if not acquired:
                logger.debug("Génération récurrente : lock détenu par un autre worker, abandon")
                return
            try:
                _run_all_tenants()
            finally:
                conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": ADVISORY_LOCK_KEY})
                conn.commit()
    else:
        _run_all_tenants()


def _run_all_tenants() -> None:
    from database import _FallbackSession

    sessions: list[tuple[str, Session]] = []
    try:
        from tenant_registry import tenant_registry
        from master_database import MasterSessionLocal
        import master_models

        master = MasterSessionLocal()
        try:
            tenants = (
                master.query(master_models.Tenant)
                .filter(master_models.Tenant.status == master_models.TenantStatus.ACTIVE)
                .all()
            )
            for tenant in tenants:
                factory = tenant_registry.get_session_factory(tenant.slug)
                sessions.append((tenant.slug, factory()))
        finally:
            master.close()
    except Exception:
        sessions = []

    if not sessions:
        sessions = [("default", _FallbackSession())]

    for slug, session in sessions:
        try:
            factures = generer_factures_dues(session)
            if factures:
                logger.info("Tenant %s : %d facture(s) récurrente(s) générée(s)", slug, len(factures))
        except Exception:
            session.rollback()
            logger.exception("Échec génération récurrente pour le tenant %s", slug)
        finally:
            session.close()
