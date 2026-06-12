"""Création des sous-comptes auxiliaires tiers et calcul de leur numéro."""
import os

from sqlalchemy.orm import Session

import models
from plan_compte_service import get_active_plan, get_chart_registry, get_compte

AUTO_CREATE_AUXILIAIRE = os.getenv("AUTO_CREATE_AUXILIAIRE", "true").lower() in ("1", "true", "yes")


def _classe_tiers(db: Session, plan: models.PlanComptable) -> models.ClasseComptable | None:
    return (
        db.query(models.ClasseComptable)
        .filter(
            models.ClasseComptable.numero == 4,
            models.ClasseComptable.chart_of_accounts == plan.value,
        )
        .order_by(models.ClasseComptable.id)
        .first()
    )


def _numero_auxiliaire(plan: models.PlanComptable, collectif: str, tiers_id: int, db: Session) -> str:
    base = collectif.rstrip("0") or collectif
    if plan == models.PlanComptable.PCG:
        prefix = base[:3]
        return f"{prefix}{tiers_id:04d}"

    registry = get_chart_registry(db, plan=plan)
    max_len = 4
    if registry and registry.numero_pattern.endswith("{6}$"):
        max_len = 6
    if len(base) >= max_len:
        return base[:max_len]
    free = max_len - len(base)
    suffix = str(tiers_id).zfill(free)[-free:]
    return f"{base}{suffix}"


def creer_comptes_auxiliaires_tiers(db: Session, tiers: models.Tiers) -> None:
    """Crée un sous-compte tiers sur le collectif du plan actif."""
    if not AUTO_CREATE_AUXILIAIRE:
        return

    plan = get_active_plan(db)
    classe = _classe_tiers(db, plan)
    if not classe:
        return

    compte_collectif_client = get_compte(
        db, models.PlanCompteRole.CLIENT_COLLECTIF, plan=plan, required=False
    )
    compte_collectif_fournisseur = get_compte(
        db, models.PlanCompteRole.FOURNISSEUR_COLLECTIF, plan=plan, required=False
    )

    if tiers.type in (models.TypeTiers.CLIENT, models.TypeTiers.LES_DEUX) and not tiers.compte_client_id:
        numero = _numero_auxiliaire(
            plan,
            (compte_collectif_client.numero if compte_collectif_client else "411"),
            tiers.id,
            db,
        )
        if not db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == plan.value,
        ).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Client {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.ACTIF,
                classe_id=classe.id,
                chart_of_accounts=plan.value,
                parent_id=(compte_collectif_client.id if compte_collectif_client else None),
                niveau=4,
                allow_manual_entry=True,
            )
            db.add(compte)
            db.flush()
            tiers.compte_client_id = compte.id
            if tiers.type == models.TypeTiers.CLIENT:
                tiers.compte_auxiliaire_id = compte.id

    if tiers.type in (models.TypeTiers.FOURNISSEUR, models.TypeTiers.LES_DEUX) and not tiers.compte_fournisseur_id:
        numero = _numero_auxiliaire(
            plan,
            (compte_collectif_fournisseur.numero if compte_collectif_fournisseur else "401"),
            tiers.id,
            db,
        )
        if not db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == plan.value,
        ).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Fournisseur {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.PASSIF,
                classe_id=classe.id,
                chart_of_accounts=plan.value,
                parent_id=(compte_collectif_fournisseur.id if compte_collectif_fournisseur else None),
                niveau=4,
                allow_manual_entry=True,
            )
            db.add(compte)
            db.flush()
            tiers.compte_fournisseur_id = compte.id
            if tiers.type == models.TypeTiers.FOURNISSEUR:
                tiers.compte_auxiliaire_id = compte.id
