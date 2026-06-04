from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

import models
import schemas
import email_service
from auth import require_admin, hash_password
from database import get_db

router = APIRouter(prefix="/users", tags=["Administration des Utilisateurs"])


@router.get("", response_model=schemas.PaginatedResponse[schemas.UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _=Depends(require_admin),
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
    db: Session = Depends(get_db),
    _=Depends(require_admin),
):
    if db.query(models.User).filter(models.User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")
        
    user = models.User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Déclencher l'envoi de l'email en arrière-plan
    background_tasks.add_task(
        email_service.send_welcome_email, 
        user.email, 
        user.full_name, 
        user_data.password
    )

    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(user),
        message="Utilisateur créé avec succès",
    )


@router.put("/{user_id}", response_model=schemas.ApiResponse[schemas.UserResponse])
def update_user(
    user_id: int,
    user_data: schemas.UserUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_admin),
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    # Email uniqueness check if changed
    if user_data.email and user_data.email != db_user.email:
        if db.query(models.User).filter(models.User.email == user_data.email).first():
            raise HTTPException(status_code=400, detail="Cet email est déjà utilisé par un autre compte")

    for field, value in user_data.model_dump(exclude_none=True).items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(db_user),
        message="Utilisateur mis à jour avec succès",
    )


@router.put("/{user_id}/password", response_model=schemas.ApiResponse[None])
def reset_password(
    user_id: int,
    reset_data: schemas.PasswordReset,
    db: Session = Depends(get_db),
    _=Depends(require_admin),
):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    db_user.hashed_password = hash_password(reset_data.new_password)
    db.commit()
    return schemas.ApiResponse[None](message="Mot de passe réinitialisé avec succès")
