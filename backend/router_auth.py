from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional

import models
import schemas
from auth import (
    create_access_token, get_current_user, hash_password, verify_password,
    require_admin, http_bearer, blacklist_token
)
from database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=schemas.ApiResponse[schemas.Token])
def login(request: schemas.LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == request.email).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte désactivé")
    token = create_access_token(user.id)

    from auth import ACCESS_TOKEN_EXPIRE_MINUTES, ENV
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=True if ENV == "production" else False,
    )

    token_data = schemas.Token(access_token=token, user=schemas.UserResponse.model_validate(user))
    return schemas.ApiResponse[schemas.Token](data=token_data)


@router.post(
    "/register",
    response_model=schemas.ApiResponse[schemas.UserResponse],
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: schemas.UserCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    if db.query(models.User).filter(models.User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")
    user = models.User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(user),
        message="Utilisateur créé avec succès",
    )


@router.get("/me", response_model=schemas.ApiResponse[schemas.UserResponse])
def me(current_user: models.User = Depends(get_current_user)):
    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(current_user),
    )


@router.post("/logout", response_model=schemas.ApiResponse[None])
def logout(
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    access_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    token = None
    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token

    if token:
        blacklist_token(token, db)

    response.delete_cookie("access_token")
    return schemas.ApiResponse[None](message="Déconnexion réussie")
