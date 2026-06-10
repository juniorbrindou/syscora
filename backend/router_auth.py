from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie, BackgroundTasks, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, sessionmaker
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
from master_database import get_master_db
from permissions import Permission, PermissionChecker, get_effective_permissions

router = APIRouter(prefix="/auth", tags=["Auth"])


def _user_response_with_permissions(user: models.User, db) -> schemas.UserResponse:
    data = schemas.UserResponse.model_validate(user)
    data.permissions = sorted(p.value for p in get_effective_permissions(user, db))
    return data


def _as_utc(dt):
    from datetime import timezone
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _set_auth_cookies(response: Response, token: str, refresh_token: str) -> None:
    from auth import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, ENV
    secure = ENV == "production"
    response.set_cookie(
        key="access_token", value=token, httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax", secure=secure,
    )
    response.set_cookie(
        key="refresh_token", value=refresh_token, httponly=True,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        expires=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax", secure=secure,
    )
    set_csrf_cookie(response)


@router.post("/login", dependencies=[Depends(rate_limit_login)])
def login(
    request: schemas.LoginRequest,
    response: Response,
    http_request: Request,
    master_db: Session = Depends(get_master_db),
):
    import master_models as mm
    from tenant_registry import tenant_registry

    # Cas 1 : pas de tenant_slug → retourne la liste des sociétés pour cet email
    if not request.tenant_slug:
        maps = (
            master_db.query(mm.UserTenantMap)
            .filter(mm.UserTenantMap.email == request.email)
            .join(mm.Tenant)
            .all()
        )
        if not maps:
            # Compatibilité mono-tenant dev : aucune map → tente la DB fallback
            from database import _FallbackSession
            db = _FallbackSession()
            try:
                return _login_in_db(db, request, response, http_request, "default")
            finally:
                db.close()

        tenants = [
            schemas.TenantInfo(
                slug=m.tenant.slug,
                name=m.tenant.name,
                plan=m.tenant.plan.value,
                status=m.tenant.status.value,
            )
            for m in maps
            if m.tenant.status == mm.TenantStatus.ACTIVE
        ]
        if len(tenants) == 1:
            # Un seul tenant actif : login direct sans sélecteur
            tenant_slug = tenants[0].slug
        else:
            # Multi-tenant : le client doit choisir
            return schemas.ApiResponse[schemas.TenantListResponse](
                success=True,
                data=schemas.TenantListResponse(tenants=tenants),
                message="Sélectionnez votre société pour continuer",
            )
    else:
        tenant_slug = request.tenant_slug

    # Cas 2 : tenant_slug fourni → authentification dans la DB tenant
    tenant = tenant_registry.get_tenant(tenant_slug, master_db)
    engine = tenant_registry.get_engine(tenant_slug)
    TenantSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = TenantSession()
    try:
        return _login_in_db(db, request, response, http_request, tenant_slug)
    finally:
        db.close()


def _login_in_db(
    db: Session,
    request: schemas.LoginRequest,
    response: Response,
    http_request: Request,
    tenant_slug: str,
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

    token = create_access_token(user.id, tenant_slug)
    refresh_token = create_refresh_token(user.id, tenant_slug)
    _set_auth_cookies(response, token, refresh_token)

    log_audit(
        db,
        user_id=user.id,
        action=models.ActionAudit.LOGIN,
        resource_type="User",
        resource_id=str(user.id),
        details=f"Connexion réussie ({user.email}) tenant={tenant_slug}",
        ip_address=get_client_ip(http_request),
        commit=True,
    )

    login_data = schemas.LoginResponse(user=_user_response_with_permissions(user, db))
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
    master_db: Session = Depends(get_master_db),
    http_request: Request = None,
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

    # Enregistre le mapping email → tenant dans la master DB
    tenant_slug = getattr(http_request.state, "tenant_slug", None) if http_request else None
    if tenant_slug:
        from seeders.master_seed import register_user_tenant
        register_user_tenant(master_db, user_data.email, tenant_slug)

    return schemas.ApiResponse[schemas.UserResponse](
        data=schemas.UserResponse.model_validate(user),
        message="Utilisateur créé avec succès",
    )


@router.get("/me", response_model=schemas.ApiResponse[schemas.UserResponse])
def me(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return schemas.ApiResponse[schemas.UserResponse](
        data=_user_response_with_permissions(current_user, db),
    )


@router.post("/switch-tenant", response_model=schemas.ApiResponse[schemas.LoginResponse])
def switch_tenant(
    body: schemas.SwitchTenantRequest,
    response: Response,
    current_user: models.User = Depends(get_current_user),
    master_db: Session = Depends(get_master_db),
):
    """Émet un nouveau JWT pour un autre tenant accessible à l'utilisateur courant."""
    import master_models as mm
    from tenant_registry import tenant_registry

    # Vérifie que cet user a bien accès au tenant cible
    user_map = (
        master_db.query(mm.UserTenantMap)
        .filter(
            mm.UserTenantMap.email == current_user.email,
            mm.UserTenantMap.tenant_slug == body.tenant_slug,
        )
        .first()
    )
    if not user_map:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas accès à cette société",
        )

    tenant = tenant_registry.get_tenant(body.tenant_slug, master_db)
    engine = tenant_registry.get_engine(body.tenant_slug)
    TenantSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = TenantSession()
    try:
        user = db.query(models.User).filter(models.User.email == current_user.email).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte introuvable dans cette société")

        token = create_access_token(user.id, body.tenant_slug)
        refresh_token = create_refresh_token(user.id, body.tenant_slug)
        _set_auth_cookies(response, token, refresh_token)

        return schemas.ApiResponse[schemas.LoginResponse](
            data=schemas.LoginResponse(user=_user_response_with_permissions(user, db)),
            message=f"Basculé vers la société '{tenant.name}'",
        )
    finally:
        db.close()


@router.post("/refresh", response_model=schemas.ApiResponse[None], dependencies=[Depends(rate_limit_refresh)])
def refresh(
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Session expirée, veuillez vous reconnecter",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not refresh_token:
        raise credentials_exception

    from auth import SECRET_KEY, ALGORITHM, ENV
    from jose import JWTError, jwt
    from sqlalchemy.orm import sessionmaker
    from tenant_registry import tenant_registry

    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            raise credentials_exception
        user_id_str: str = payload.get("sub")
        tenant_slug: str = payload.get("tenant")
        if user_id_str is None or tenant_slug is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except JWTError:
        raise credentials_exception

    # Ouvre la session tenant pour vérifier blacklist + user
    engine = tenant_registry.get_engine(tenant_slug)
    TenantSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = TenantSession()
    try:
        is_blacklisted = db.query(models.BlacklistedToken).filter(
            models.BlacklistedToken.token == refresh_token
        ).first()
        if is_blacklisted:
            raise credentials_exception

        user = db.query(models.User).filter(models.User.id == user_id).first()
        if not user or not user.is_active:
            raise credentials_exception

        # Rotation : blackliste l'ancien refresh token
        blacklist_token(refresh_token, db)

        new_access = create_access_token(user.id, tenant_slug)
        new_refresh = create_refresh_token(user.id, tenant_slug)
        _set_auth_cookies(response, new_access, new_refresh)
    finally:
        db.close()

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

        reset_token = models.PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=expires_at,
            is_used=False
        )
        db.add(reset_token)
        db.commit()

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

    return schemas.ApiResponse[None](
        message="Si cette adresse est associée à un compte non vérifié, un nouvel email a été envoyé."
    )
