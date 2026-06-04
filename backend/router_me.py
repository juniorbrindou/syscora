from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user, hash_password, require_admin, verify_password
from database import get_db

router = APIRouter(tags=["Mon Profil"])


@router.put("/me", response_model=schemas.ApiResponse[schemas.UserResponse])
def update_profile(
    data: schemas.ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if data.email and data.email != current_user.email:
        if db.query(models.User).filter(models.User.email == data.email).first():
            raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")
        current_user.email = data.email

    if data.full_name is not None:
        current_user.full_name = data.full_name

    db.commit()
    db.refresh(current_user)

    _audit(db, current_user, models.ActionAudit.UPDATE, "User", str(current_user.id), "Mise à jour du profil")
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(current_user),
        message="Profil mis à jour avec succès",
    )


@router.put("/me/password", response_model=schemas.ApiResponse[None])
def change_own_password(
    data: schemas.ProfilePasswordChange,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect")

    current_user.hashed_password = hash_password(data.new_password)
    db.commit()

    _audit(db, current_user, models.ActionAudit.UPDATE, "User", str(current_user.id), "Changement de mot de passe")
    return schemas.ApiResponse[None](message="Mot de passe modifié avec succès")


@router.get("/audit-logs", response_model=schemas.PaginatedResponse[schemas.AuditLogResponse])
def list_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    resource_type: str = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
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


def _audit(
    db: Session,
    user: models.User,
    action: models.ActionAudit,
    resource_type: str,
    resource_id: str,
    details: str = None,
    ip: str = None,
):
    log = models.AuditLog(
        user_id=user.id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip,
    )
    db.add(log)
    db.commit()
