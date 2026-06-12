from messages import ErrorMsg, SuccessMsg
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

import models
import schemas
from audit_service import log_audit
from auth import get_current_user, hash_password, verify_password
from database import get_db
from permissions import Permission, PermissionChecker, ROLE_PERMISSIONS, get_effective_permissions

router = APIRouter(tags=["Mon Profil"])


@router.get("/me/tenant-info", response_model=schemas.ApiResponse[schemas.TenantInfoResponse])
def get_tenant_info(
    request: Request,
    _: models.User = Depends(get_current_user),
):
    tenant_slug = getattr(request.state, "tenant_slug", None)
    if not tenant_slug:
        raise HTTPException(status_code=404, detail=ErrorMsg.AUCUN_TENANT_ACTIF_DANS_CE_CONTEXTE)

    try:
        from master_database import get_master_db as _get_master_db
        from master_models import Tenant
        master_db = next(_get_master_db())
        tenant = master_db.query(Tenant).filter(Tenant.slug == tenant_slug).first()
        master_db.close()
    except Exception:
        tenant = None

    if not tenant:
        return schemas.ApiResponse[schemas.TenantInfoResponse](
            data=schemas.TenantInfoResponse(
                slug=tenant_slug,
                name=tenant_slug,
                plan="PCG",
                status="active",
            )
        )

    return schemas.ApiResponse[schemas.TenantInfoResponse](
        data=schemas.TenantInfoResponse(
            slug=tenant.slug,
            name=tenant.name,
            plan=tenant.plan.value if hasattr(tenant.plan, "value") else str(tenant.plan),
            status=tenant.status.value if hasattr(tenant.status, "value") else str(tenant.status),
            expires_at=tenant.expires_at,
        )
    )


@router.get("/me", response_model=schemas.ApiResponse[schemas.UserResponse])
def get_me(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    effective = get_effective_permissions(current_user, db)
    data = schemas.UserResponse.model_validate(current_user)
    data.permissions = sorted(p.value for p in effective)
    return schemas.ApiResponse[schemas.UserResponse](data=data)


@router.put("/me", response_model=schemas.ApiResponse[schemas.UserResponse])
def update_profile(
    data: schemas.ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if data.email and data.email != current_user.email:
        if db.query(models.User).filter(models.User.email == data.email).first():
            raise HTTPException(status_code=400, detail=ErrorMsg.CET_EMAIL_EST_DEJA_UTILISE)
        current_user.email = data.email

    if data.full_name is not None:
        current_user.full_name = data.full_name

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="User",
        resource_id=str(current_user.id),
        details="Mise à jour du profil",
    )
    db.commit()
    db.refresh(current_user)
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(current_user),
        message=SuccessMsg.PROFIL_MIS_A_JOUR_AVEC_SUCCES,
    )


@router.put("/me/password", response_model=schemas.ApiResponse[None])
def change_own_password(
    data: schemas.ProfilePasswordChange,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail=ErrorMsg.MOT_DE_PASSE_ACTUEL_INCORRECT)

    current_user.hashed_password = hash_password(data.new_password)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="User",
        resource_id=str(current_user.id),
        details="Changement de mot de passe",
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.MOT_DE_PASSE_MODIFIE_AVEC_SUCCES)


@router.get("/audit-logs", response_model=schemas.PaginatedResponse[schemas.AuditLogResponse])
def list_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    resource_type: str = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.AUDIT_READ)),
):
    q = db.query(models.AuditLog).order_by(models.AuditLog.created_at.desc())
    if resource_type:
        q = q.filter(models.AuditLog.resource_type == resource_type)
    total = q.count()
    items = q.offset(skip).limit(limit).all()

    results = []
    for log in items:
        r = schemas.AuditLogResponse.model_validate(log)
        if log.user:
            r.user_email = log.user.email
        results.append(r)

    return schemas.PaginatedResponse[schemas.AuditLogResponse](
        data=results,
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )
