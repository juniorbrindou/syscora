from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie, BackgroundTasks, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import (
    create_access_token, create_refresh_token, get_current_user, hash_password, verify_password,
    http_bearer, blacklist_token, rate_limit_login, rate_limit_refresh,
    rate_limit_resend_verification,
    rate_limit_forgot_password, rate_limit_token_auth,
)
from csrf import clear_csrf_cookie, set_csrf_cookie
from database import get_db
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/auth", tags=["Auth"])


def _as_utc(dt):
    from datetime import timezone
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@router.post("/login", response_model=schemas.ApiResponse[schemas.LoginResponse], dependencies=[Depends(rate_limit_login)])
def login(
    request: schemas.LoginRequest,
    response: Response,
    http_request: Request,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == request.email).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte désactivé")
    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="EMAIL_NOT_VERIFIED",
        )
    token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    from auth import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, ENV
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=True if ENV == "production" else False,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        expires=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax",
        secure=True if ENV == "production" else False,
    )
    set_csrf_cookie(response)

    log_audit(
        db,
        user_id=user.id,
        action=models.ActionAudit.LOGIN,
        resource_type="User",
        resource_id=str(user.id),
        details=f"Connexion réussie ({user.email})",
        ip_address=get_client_ip(http_request),
        commit=True,
    )

    login_data = schemas.LoginResponse(user=schemas.UserResponse.model_validate(user))
    return schemas.ApiResponse[schemas.LoginResponse](data=login_data)


@router.post(
    "/register",
    response_model=schemas.ApiResponse[schemas.UserResponse],
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: schemas.UserCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(PermissionChecker(Permission.USERS_WRITE)),
):
    if not user_data.password:
        raise HTTPException(status_code=400, detail="Mot de passe requis pour l'inscription directe")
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


@router.post("/refresh", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_refresh)])
def refresh(
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Session expirée, veuillez vous reconnecter",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not refresh_token:
        raise credentials_exception

    from auth import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, ENV
    from jose import JWTError, jwt

    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            raise credentials_exception
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except JWTError:
        raise credentials_exception

    # Check if refresh token is blacklisted
    is_blacklisted = db.query(models.BlacklistedToken).filter(
        models.BlacklistedToken.token == refresh_token
    ).first()
    if is_blacklisted:
        raise credentials_exception

    # Get user
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user or not user.is_active:
        raise credentials_exception

    # Token Rotation: Blacklist the old refresh token!
    blacklist_token(refresh_token, db)

    # Generate new tokens
    new_access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)

    # Set new cookies
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=True if ENV == "production" else False,
    )
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        expires=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax",
        secure=True if ENV == "production" else False,
    )
    set_csrf_cookie(response)

    return schemas.ApiResponse[None](message="Jeton rafraîchi avec succès")


@router.post("/logout", response_model=schemas.ApiResponse[None])
def logout(
    response: Response,
    http_request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    access_token: Optional[str] = Cookie(None),
    refresh_token: Optional[str] = Cookie(None),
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

    if refresh_token:
        blacklist_token(refresh_token, db)

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    clear_csrf_cookie(response)

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.LOGOUT,
        resource_type="User",
        resource_id=str(current_user.id),
        details=f"Déconnexion ({current_user.email})",
        ip_address=get_client_ip(http_request),
        commit=True,
    )

    return schemas.ApiResponse[None](message="Déconnexion réussie")


@router.post("/forgot-password", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_forgot_password)])
def forgot_password(
    request: schemas.ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.email == request.email).first()
    if user and user.is_active:
        import secrets
        from datetime import datetime, timedelta, timezone
        import email_service

        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)

        # Enregistrer en BDD
        reset_token = models.PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=expires_at,
            is_used=False
        )
        db.add(reset_token)
        db.commit()

        # Envoi d'email en arrière-plan
        background_tasks.add_task(
            email_service.send_password_reset_email,
            user.email,
            user.full_name,
            token
        )

    return schemas.ApiResponse[None](
        message="Si cette adresse email est valide, un email de réinitialisation de mot de passe a été envoyé."
    )


@router.post("/reset-password", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_token_auth)])
def reset_password(
    request: schemas.ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone
    from auth import hash_password

    reset_token = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token == request.token,
        models.PasswordResetToken.is_used == False
    ).first()

    if not reset_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jeton de réinitialisation invalide ou déjà utilisé"
        )

    now = datetime.now(timezone.utc)
    if _as_utc(reset_token.expires_at) < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jeton de réinitialisation expiré"
        )

    user = db.query(models.User).filter(models.User.id == reset_token.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Utilisateur introuvable ou désactivé"
        )

    user.hashed_password = hash_password(request.new_password)
    reset_token.is_used = True
    db.commit()

    return schemas.ApiResponse[None](
        message="Votre mot de passe a été réinitialisé avec succès."
    )


@router.post("/verify-email", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_token_auth)])
def verify_email(
    request: schemas.VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone

    token_row = db.query(models.EmailVerificationToken).filter(
        models.EmailVerificationToken.token == request.token,
        models.EmailVerificationToken.is_used == False,
    ).first()

    if not token_row:
        raise HTTPException(status_code=400, detail="Lien de vérification invalide ou déjà utilisé")

    if _as_utc(token_row.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Lien de vérification expiré")

    user = db.query(models.User).filter(models.User.id == token_row.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Utilisateur introuvable ou désactivé")

    user.is_email_verified = True
    if request.new_password:
        user.hashed_password = hash_password(request.new_password)
    token_row.is_used = True
    db.commit()

    message = (
        "Email vérifié et mot de passe défini. Vous pouvez maintenant vous connecter."
        if request.new_password
        else "Email vérifié avec succès. Vous pouvez maintenant vous connecter."
    )
    return schemas.ApiResponse[None](message=message)


@router.post("/resend-verification", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_resend_verification)])
def resend_verification(
    request: schemas.ResendVerificationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    import secrets
    from datetime import datetime, timedelta, timezone
    import email_service

    user = db.query(models.User).filter(models.User.email == request.email).first()
    if user and user.is_active and not user.is_email_verified:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=48)

        # Invalider les anciens tokens non utilisés
        db.query(models.EmailVerificationToken).filter(
            models.EmailVerificationToken.user_id == user.id,
            models.EmailVerificationToken.is_used == False,
        ).update({"is_used": True})

        db.add(models.EmailVerificationToken(
            user_id=user.id,
            token=token,
            expires_at=expires_at,
        ))
        db.commit()

        background_tasks.add_task(
            email_service.send_verification_email,
            user.email,
            user.full_name,
            token,
        )

    # Réponse neutre pour ne pas révéler si l'email existe
    return schemas.ApiResponse[None](
        message="Si cette adresse est associée à un compte non vérifié, un nouvel email a été envoyé."
    )
