from messages import ErrorMsg, SuccessMsg
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks, Request
from sqlalchemy.orm import Session
from typing import List

import models
import schemas
import email_service
from audit_service import get_client_ip, log_audit
from auth import hash_password
from database import get_db
from permissions import (
    Permission, PermissionChecker, ROLE_PERMISSIONS, get_effective_permissions
)

router = APIRouter(prefix="/users", tags=["Administration des Utilisateurs"])

_require_users_read  = Depends(PermissionChecker(Permission.USERS_READ))
_require_users_write = Depends(PermissionChecker(Permission.USERS_WRITE))


@router.get("", response_model=schemas.PaginatedResponse[schemas.UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _=_require_users_read,
):
    q = db.query(models.User).order_by(models.User.created_at.desc())
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.UserResponse](
        data=[schemas.UserResponse.model_validate(u) for u in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.post("", response_model=schemas.ApiResponse[schemas.UserResponse], status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: schemas.UserCreate,
    background_tasks: BackgroundTasks,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.USERS_WRITE)),
):
    if db.query(models.User).filter(models.User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail=ErrorMsg.CET_EMAIL_EST_DEJA_UTILISE)

    initial_password = user_data.password or secrets.token_urlsafe(32)
    user = models.User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hash_password(initial_password),
        role=user_data.role,
        is_active=True,
        is_email_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = secrets.token_urlsafe(32)
    db.add(models.EmailVerificationToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=48),
    ))
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="User",
        resource_id=str(user.id),
        details=f"Création utilisateur {user.email}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()

    background_tasks.add_task(
        email_service.send_verification_email,
        user.email,
        user.full_name,
        token,
    )

    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(user),
        message=SuccessMsg.UTILISATEUR_CREE_UN_EMAIL_D_ACTIVATION_AVEC_LIEN,
    )


@router.put("/{user_id}", response_model=schemas.ApiResponse[schemas.UserResponse])
def update_user(
    user_id: int,
    user_data: schemas.UserUpdate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.USERS_WRITE)),
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=ErrorMsg.UTILISATEUR_INTROUVABLE)

    update_data = user_data.model_dump(exclude_none=True)

    if "role" in update_data and current_user.role != models.RoleEnum.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorMsg.SEUL_UN_ADMINISTRATEUR_PEUT_MODIFIER_LE_ROLE_D,
        )

    # Email uniqueness check if changed
    if user_data.email and user_data.email != db_user.email:
        if db.query(models.User).filter(models.User.email == user_data.email).first():
            raise HTTPException(status_code=400, detail=ErrorMsg.CET_EMAIL_EST_DEJA_UTILISE_PAR_UN_AUTRE)

    for field, value in update_data.items():
        setattr(db_user, field, value)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="User",
        resource_id=str(user_id),
        details=f"Mise à jour utilisateur {db_user.email}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    db.refresh(db_user)
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(db_user),
        message=SuccessMsg.UTILISATEUR_MIS_A_JOUR_AVEC_SUCCES,
    )


@router.put("/{user_id}/password", response_model=schemas.ApiResponse[None])
def reset_password(
    user_id: int,
    reset_data: schemas.PasswordReset,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.USERS_WRITE)),
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=ErrorMsg.UTILISATEUR_INTROUVABLE)

    db_user.hashed_password = hash_password(reset_data.new_password)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="User",
        resource_id=str(user_id),
        details=f"Réinitialisation mot de passe {db_user.email}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.MOT_DE_PASSE_REINITIALISE_AVEC_SUCCES)


@router.get("/{user_id}/permissions", response_model=schemas.ApiResponse[schemas.UserPermissionsResponse])
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    _=_require_users_read,
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=ErrorMsg.UTILISATEUR_INTROUVABLE)

    role_perms = ROLE_PERMISSIONS.get(db_user.role, set())
    overrides = db.query(models.UserPermission).filter(models.UserPermission.user_id == user_id).all()
    effective = get_effective_permissions(db_user, db)

    return schemas.ApiResponse[schemas.UserPermissionsResponse](
        data=schemas.UserPermissionsResponse(
            user_id=user_id,
            role=db_user.role,
            role_permissions=sorted(p.value for p in role_perms),
            overrides=[schemas.PermissionOverride(permission=o.permission, granted=o.granted) for o in overrides],
            effective_permissions=sorted(p.value for p in effective),
        )
    )


@router.put("/{user_id}/permissions", response_model=schemas.ApiResponse[schemas.UserPermissionsResponse])
def set_user_permissions(
    user_id: int,
    data: schemas.UserPermissionsUpdate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(PermissionChecker(Permission.USERS_WRITE)),
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail=ErrorMsg.UTILISATEUR_INTROUVABLE)

    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorMsg.VOUS_NE_POUVEZ_PAS_MODIFIER_VOS_PROPRES_PERMISSIONS,
        )
    if db_user.role == models.RoleEnum.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorMsg.LES_PERMISSIONS_D_UN_ADMINISTRATEUR_NE_PEUVENT_PAS,
        )

    # Containment : on ne peut octroyer que des permissions que l'on possède soi-même
    granter_permissions = get_effective_permissions(current_user, db)
    valid_permissions = {p.value for p in Permission}
    for override in data.overrides:
        if override.permission not in valid_permissions:
            raise HTTPException(status_code=400, detail=f"Permission inconnue : {override.permission}")
        if override.granted and Permission(override.permission) not in granter_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Vous ne pouvez pas octroyer une permission que vous ne possédez pas : {override.permission}",
            )

    # Supprimer toutes les surcharges existantes et remplacer
    db.query(models.UserPermission).filter(models.UserPermission.user_id == user_id).delete()
    for override in data.overrides:
        db.add(models.UserPermission(
            user_id=user_id,
            permission=override.permission,
            granted=override.granted,
        ))
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.UPDATE,
        resource_type="User",
        resource_id=str(user_id),
        details=f"Modification permissions utilisateur {db_user.email}",
        ip_address=get_client_ip(http_request),
    )
    db.commit()

    role_perms = ROLE_PERMISSIONS.get(db_user.role, set())
    overrides_saved = db.query(models.UserPermission).filter(models.UserPermission.user_id == user_id).all()
    effective = get_effective_permissions(db_user, db)

    return schemas.ApiResponse[schemas.UserPermissionsResponse](
        data=schemas.UserPermissionsResponse(
            user_id=user_id,
            role=db_user.role,
            role_permissions=sorted(p.value for p in role_perms),
            overrides=[schemas.PermissionOverride(permission=o.permission, granted=o.granted) for o in overrides_saved],
            effective_permissions=sorted(p.value for p in effective),
        ),
        message=SuccessMsg.PERMISSIONS_MISES_A_JOUR_AVEC_SUCCES,
    )
