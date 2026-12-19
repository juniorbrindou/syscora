from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from plan_compte_service import get_active_plan, get_chart_registry
from permissions import Permission, PermissionChecker

router = APIRouter(tags=["Plan Comptable"])

PLAN_LIBELLES = {
    models.PlanComptable.PCG: "Plan Comptable Général (France)",
    models.PlanComptable.SYSCOHADA: "Système Comptable OHADA (Afrique)",
}


def _compte_numero_existe(db: Session, numero: str, plan: models.PlanComptable, exclude_id: int | None = None) -> bool:
    q = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero == numero,
        models.CompteGeneral.chart_of_accounts == plan.value,
    )
    if exclude_id:
        q = q.filter(models.CompteGeneral.id != exclude_id)
    return q.first() is not None


# ── Plan actif ────────────────────────────────────────────────────────────────

@router.get("/pcg/plan", response_model=schemas.ApiResponse[schemas.PlanComptableResponse])
def get_plan_actif(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    plan = get_active_plan(db)
    registry = get_chart_registry(db, plan=plan)
    return schemas.ApiResponse(
        data=schemas.PlanComptableResponse(
            plan=plan,
            libelle=(registry.libelle if registry else PLAN_LIBELLES[plan]),
            version=(registry.version if registry else None),
            locale=(registry.locale if registry else None),
            numero_pattern=(registry.numero_pattern if registry else None),
            seed_version=(registry.seed_version if registry else None),
        )
    )


@router.put("/pcg/plan", response_model=schemas.ApiResponse[schemas.PlanComptableResponse])
def set_plan_actif(
    data: schemas.PlanComptableUpdate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.PCG_WRITE)),
):
    old_plan = get_active_plan(db)
    if old_plan != data.plan:
        has_gl_for_old_plan = (
            db.query(models.LigneEcriture.id)
            .join(models.CompteGeneral, models.LigneEcriture.compte_id == models.CompteGeneral.id)
            .filter(models.CompteGeneral.chart_of_accounts == old_plan.value)
            .first()
        )
        if has_gl_for_old_plan:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Bascule de plan refusée : des écritures existent déjà "
                    f"sur le plan {old_plan.value}"
                ),
            )

    setting = db.query(models.GlobalSetting).filter(
        models.GlobalSetting.key == "plan_comptable"
    ).first()
    if setting:
        setting.value = data.plan
    else:
        db.add(models.GlobalSetting(key="plan_comptable", value=data.plan))

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="PlanComptable",
        resource_id=data.plan.value,
        details=f"Bascule plan comptable {old_plan.value} → {data.plan.value}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    registry = get_chart_registry(db, plan=data.plan)
    return schemas.ApiResponse(
        data=schemas.PlanComptableResponse(
            plan=data.plan,
            libelle=(registry.libelle if registry else PLAN_LIBELLES[data.plan]),
            version=(registry.version if registry else None),
            locale=(registry.locale if registry else None),
            numero_pattern=(registry.numero_pattern if registry else None),
            seed_version=(registry.seed_version if registry else None),
        ),
        message=f"Plan comptable basculé vers {PLAN_LIBELLES[data.plan]}",
    )


# ── Classes comptables ────────────────────────────────────────────────────────

@router.get("/pcg/classes", response_model=schemas.ApiResponse[list[schemas.ClasseComptableResponse]])
def list_classes(
    plan: models.PlanComptable = Query(None, description="Filtre par plan (défaut : plan actif)"),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    plan = plan or get_active_plan(db)
    classes = (
        db.query(models.ClasseComptable)
        .filter(models.ClasseComptable.chart_of_accounts == plan.value)
        .order_by(models.ClasseComptable.numero)
        .all()
    )
    return schemas.ApiResponse(data=[schemas.ClasseComptableResponse.model_validate(c) for c in classes])


# ── Comptes généraux ──────────────────────────────────────────────────────────

@router.get("/pcg/comptes", response_model=schemas.PaginatedResponse[schemas.CompteGeneralResponse])
def list_comptes_generaux(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    classe_id: int = Query(None),
    type: models.TypeCompteGeneral = Query(None),
    search: str = Query(None),
    prefixe: str = Query(None, max_length=10, description="Numéro commençant par (ex. 5 pour la classe 5)"),
    plan: models.PlanComptable = Query(None, description="Filtre par plan (défaut : plan actif)"),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    plan = plan or get_active_plan(db)
    q = (
        db.query(models.CompteGeneral)
        .options(joinedload(models.CompteGeneral.classe))
        .filter(models.CompteGeneral.chart_of_accounts == plan.value)
        .order_by(models.CompteGeneral.numero)
    )
    if classe_id:
        q = q.filter(models.CompteGeneral.classe_id == classe_id)
    if type:
        q = q.filter(models.CompteGeneral.type == type)
    if prefixe:
        q = q.filter(models.CompteGeneral.numero.like(f"{prefixe}%"))
    if search:
        q = q.filter(
            models.CompteGeneral.numero.ilike(f"%{search}%") |
            models.CompteGeneral.libelle.ilike(f"%{search}%")
        )
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.CompteGeneralResponse](
        data=[schemas.CompteGeneralResponse.model_validate(c) for c in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("/pcg/comptes", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse], status_code=status.HTTP_201_CREATED)
def create_compte_general(
    data: schemas.CompteGeneralCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.PCG_WRITE)),
):
    plan = data.chart_of_accounts or get_active_plan(db)

    if _compte_numero_existe(db, data.numero, plan):
        raise HTTPException(status_code=400, detail=ErrorMsg.CE_NUMERO_DE_COMPTE_EXISTE_DEJA_DANS_CE)

    classe = db.query(models.ClasseComptable).filter(
        models.ClasseComptable.id == data.classe_id,
        models.ClasseComptable.chart_of_accounts == plan.value,
    ).first()
    if not classe:
        raise HTTPException(status_code=404, detail=ErrorMsg.CLASSE_COMPTABLE_INTROUVABLE_DANS_CE_PLAN)

    payload = data.model_dump()
    payload["chart_of_accounts"] = plan
    compte = models.CompteGeneral(**payload)
    db.add(compte)
    db.commit()
    db.refresh(compte)
    return schemas.ApiResponse(
        data=schemas.CompteGeneralResponse.model_validate(compte),
        message=SuccessMsg.COMPTE_CREE_AVEC_SUCCES,
    )


@router.get("/pcg/comptes/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse])
def get_compte_general(
    compte_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    compte = (
        db.query(models.CompteGeneral)
        .options(joinedload(models.CompteGeneral.classe))
        .filter(models.CompteGeneral.id == compte_id)
        .first()
    )
    if not compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_INTROUVABLE)
    return schemas.ApiResponse(data=schemas.CompteGeneralResponse.model_validate(compte))


@router.put("/pcg/comptes/{compte_id}", response_model=schemas.ApiResponse[schemas.CompteGeneralResponse])
def update_compte_general(
    compte_id: int,
    data: schemas.CompteGeneralUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.PCG_WRITE)),
):
    compte = db.query(models.CompteGeneral).filter(models.CompteGeneral.id == compte_id).first()
    if not compte:
        raise HTTPException(status_code=404, detail=ErrorMsg.COMPTE_INTROUVABLE)

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(compte, field, value)
    db.commit()
    db.refresh(compte)
    return schemas.ApiResponse(
        data=schemas.CompteGeneralResponse.model_validate(compte),
        message=SuccessMsg.COMPTE_MIS_A_JOUR,
    )


# ── Taux TVA ──────────────────────────────────────────────────────────────────

@router.get("/pcg/tva", response_model=schemas.ApiResponse[list[schemas.TauxTVAResponse]])
def list_taux_tva(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    taux = db.query(models.TauxTVA).filter(models.TauxTVA.is_active == True).order_by(models.TauxTVA.taux).all()
    return schemas.ApiResponse(data=[schemas.TauxTVAResponse.model_validate(t) for t in taux])


@router.post("/pcg/tva", response_model=schemas.ApiResponse[schemas.TauxTVAResponse], status_code=status.HTTP_201_CREATED)
def create_taux_tva(
    data: schemas.TauxTVACreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.PCG_WRITE)),
):
    tva = models.TauxTVA(**data.model_dump())
    db.add(tva)
    db.commit()
    db.refresh(tva)
    return schemas.ApiResponse(data=schemas.TauxTVAResponse.model_validate(tva), message=SuccessMsg.TAUX_TVA_CREE)


@router.get("/pcg/config", response_model=schemas.ApiResponse[schemas.PlanCompteConfigResponse])
def get_plan_config(
    plan: models.PlanComptable = Query(None, description="Filtre par plan (défaut : plan actif)"),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    plan = plan or get_active_plan(db)
    registry = get_chart_registry(db, plan=plan, required=True)
    rows = (
        db.query(models.PlanCompteConfig)
        .join(models.CompteGeneral, models.PlanCompteConfig.compte_general_id == models.CompteGeneral.id)
        .filter(models.PlanCompteConfig.chart_registry_id == registry.id)
        .order_by(models.PlanCompteConfig.role)
        .all()
    )
    items = [
        schemas.PlanCompteConfigItemResponse(
            id=row.id,
            role=row.role,
            chart_code=plan,
            compte_general_id=row.compte_general_id,
            numero=row.compte_general.numero,
            libelle=row.compte_general.libelle,
        )
        for row in rows
    ]
    return schemas.ApiResponse(
        data=schemas.PlanCompteConfigResponse(plan=plan, items=items)
    )
