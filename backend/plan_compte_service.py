from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

import models


PLAN_ROLE_TO_SYSTEM_ROLE: dict[models.PlanCompteRole, models.SystemAccountRole] = {
    models.PlanCompteRole.CLIENT_COLLECTIF: models.SystemAccountRole.CLIENT,
    models.PlanCompteRole.FOURNISSEUR_COLLECTIF: models.SystemAccountRole.FOURNISSEUR,
    models.PlanCompteRole.BANQUE: models.SystemAccountRole.BANQUE,
    models.PlanCompteRole.CAISSE: models.SystemAccountRole.CAISSE,
    models.PlanCompteRole.TVA_COLLECTEE: models.SystemAccountRole.TVA_COLLECTEE,
    models.PlanCompteRole.TVA_DEDUCTIBLE: models.SystemAccountRole.TVA_DEDUCTIBLE,
    models.PlanCompteRole.CAPITAL: models.SystemAccountRole.CAPITAL,
    models.PlanCompteRole.RESULTAT: models.SystemAccountRole.RESULTAT,
}

LEGACY_ROLE_NUMBERS: dict[models.PlanComptable, dict[models.PlanCompteRole, str]] = {
    models.PlanComptable.PCG: {
        models.PlanCompteRole.CLIENT_COLLECTIF: "411000",
        models.PlanCompteRole.FOURNISSEUR_COLLECTIF: "401000",
        models.PlanCompteRole.BANQUE: "512000",
        models.PlanCompteRole.CAISSE: "530000",
        models.PlanCompteRole.TVA_COLLECTEE: "445700",
        models.PlanCompteRole.TVA_DEDUCTIBLE: "445660",
        models.PlanCompteRole.CAPITAL: "101000",
        models.PlanCompteRole.RESULTAT: "120000",
    },
    models.PlanComptable.SYSCOHADA: {
        models.PlanCompteRole.CLIENT_COLLECTIF: "411",
        models.PlanCompteRole.FOURNISSEUR_COLLECTIF: "401",
        models.PlanCompteRole.BANQUE: "521",
        models.PlanCompteRole.CAISSE: "531",
        models.PlanCompteRole.TVA_COLLECTEE: "4431",
        models.PlanCompteRole.TVA_DEDUCTIBLE: "4451",
        models.PlanCompteRole.CAPITAL: "101",
        models.PlanCompteRole.RESULTAT: "129",
    },
}


def get_active_plan(db: Session) -> models.PlanComptable:
    setting = db.query(models.GlobalSetting).filter(
        models.GlobalSetting.key == "plan_comptable"
    ).first()
    if setting:
        try:
            return models.PlanComptable(setting.value)
        except ValueError:
            pass
    return models.PlanComptable.PCG


def get_chart_registry(
    db: Session,
    plan: models.PlanComptable | None = None,
    *,
    required: bool = False,
) -> models.ChartRegistry | None:
    current_plan = plan or get_active_plan(db)
    registry = db.query(models.ChartRegistry).filter(
        models.ChartRegistry.code == current_plan.value
    ).first()
    if required and not registry:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Registre plan absent pour {current_plan.value}",
        )
    return registry


def ensure_plan_compte_config_from_roles(
    db: Session,
    plan: models.PlanComptable,
) -> None:
    registry = get_chart_registry(db, plan, required=True)
    existing = {
        row.role: row
        for row in db.query(models.PlanCompteConfig).filter(
            models.PlanCompteConfig.chart_registry_id == registry.id
        ).all()
    }

    for role, system_role in PLAN_ROLE_TO_SYSTEM_ROLE.items():
        if role in existing:
            continue
        compte = db.query(models.CompteGeneral).filter(
            models.CompteGeneral.chart_of_accounts == plan.value,
            models.CompteGeneral.system_role == system_role,
            models.CompteGeneral.is_active == True,  # noqa: E712
        ).first()
        if not compte:
            continue
        db.add(
            models.PlanCompteConfig(
                chart_registry_id=registry.id,
                role=role,
                compte_general_id=compte.id,
            )
        )
    db.flush()


def get_compte(
    db: Session,
    role: models.PlanCompteRole,
    *,
    plan: models.PlanComptable | None = None,
    required: bool = True,
) -> models.CompteGeneral | None:
    current_plan = plan or get_active_plan(db)
    cache_key = f"{current_plan.value}:{role.value}"
    cache = db.info.setdefault("_plan_compte_cache", {})
    if cache_key in cache:
        return cache[cache_key]

    registry = get_chart_registry(db, current_plan, required=False)

    compte = None
    if registry:
        cfg = (
            db.query(models.PlanCompteConfig)
            .options(joinedload(models.PlanCompteConfig.compte_general))
            .filter(
                models.PlanCompteConfig.chart_registry_id == registry.id,
                models.PlanCompteConfig.role == role,
            )
            .first()
        )
        compte = cfg.compte_general if cfg else None

    if not compte:
        system_role = PLAN_ROLE_TO_SYSTEM_ROLE.get(role)
        if system_role:
            compte = db.query(models.CompteGeneral).filter(
                models.CompteGeneral.chart_of_accounts == current_plan.value,
                models.CompteGeneral.system_role == system_role,
                models.CompteGeneral.is_active == True,  # noqa: E712
            ).first()
        if not compte:
            numero = LEGACY_ROLE_NUMBERS.get(current_plan, {}).get(role)
            if numero:
                compte = db.query(models.CompteGeneral).filter(
                    models.CompteGeneral.chart_of_accounts == current_plan.value,
                    models.CompteGeneral.numero == numero,
                    models.CompteGeneral.is_active == True,  # noqa: E712
                ).first()
        if compte and registry:
            existing_cfg = db.query(models.PlanCompteConfig).filter(
                models.PlanCompteConfig.chart_registry_id == registry.id,
                models.PlanCompteConfig.role == role,
            ).first()
            if not existing_cfg:
                db.add(
                    models.PlanCompteConfig(
                        chart_registry_id=registry.id,
                        role=role,
                        compte_general_id=compte.id,
                    )
                )
                db.flush()

    if required and not compte:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Configuration compte manquante pour le rôle {role.value} "
                f"sur le plan {current_plan.value}"
            ),
        )

    cache[cache_key] = compte
    return compte

