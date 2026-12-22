"""Routes SuperAdmin : gestion des tenants de la plateforme."""
from __future__ import annotations

import re
import secrets
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy.orm import Session

import master_models as mm
import schemas
from auth import (
    ENV,
    SECRET_KEY,
    ALGORITHM,
    create_superadmin_access_token,
    http_bearer,
    rate_limit_login,
    verify_password,
    SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES,
)
from master_database import get_master_db
from messages import ErrorMsg, SuccessMsg

router = APIRouter(prefix="/superadmin", tags=["SuperAdmin"])


# ── Schémas superadmin ────────────────────────────────────────────────────────

class SuperadminLoginRequest(BaseModel):
    email: str  # pas de EmailStr : le compte par défaut est en « .local », que la validation stricte refuse
    password: str


class SuperadminMeResponse(BaseModel):
    email: str
    role: str = "superadmin"


class TenantListData(BaseModel):
    tenants: list[schemas.TenantInfo]
    total: int


class TenantCreateRequest(BaseModel):
    name: str
    slug: Optional[str] = None
    plan: str = "SYSCOHADA"
    admin_email: str
    admin_password: Optional[str] = None
    demo_data: bool = False


class TenantUpdateRequest(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None


class TenantDetailResponse(BaseModel):
    slug: str
    name: str
    plan: str
    status: str
    files_path: str
    created_at: str
    expires_at: Optional[str] = None


# ── Dépendance super-admin ────────────────────────────────────────────────────

def _require_superadmin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    superadmin_token: Optional[str] = Cookie(None),
    master_db: Session = Depends(get_master_db),
) -> mm.SuperAdmin:
    token = credentials.credentials if credentials else superadmin_token
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=ErrorMsg.AUTHENTIFICATION_SUPER_ADMIN_REQUISE,
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("role") != "superadmin" or payload.get("type") == "refresh":
            raise credentials_exception
        email = payload.get("sub")
        if not email:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    admin = master_db.query(mm.SuperAdmin).filter(mm.SuperAdmin.email == email).first()
    if admin is None or not admin.is_active:
        raise credentials_exception
    return admin


def _set_superadmin_cookie(response: Response, token: str) -> None:
    secure = ENV == "production"
    response.set_cookie(
        key="superadmin_token",
        value=token,
        httponly=True,
        max_age=SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=secure,
    )


# ── Auth super-admin ──────────────────────────────────────────────────────────

@router.post("/login", response_model=schemas.ApiResponse[SuperadminMeResponse], dependencies=[Depends(rate_limit_login)])
def superadmin_login(
    body: SuperadminLoginRequest,
    response: Response,
    master_db: Session = Depends(get_master_db),
):
    admin = master_db.query(mm.SuperAdmin).filter(mm.SuperAdmin.email == body.email).first()
    if not admin or not verify_password(body.password, admin.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorMsg.EMAIL_OU_MOT_DE_PASSE_INCORRECT,
        )
    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ErrorMsg.COMPTE_DESACTIVE)

    token = create_superadmin_access_token(admin.email)
    _set_superadmin_cookie(response, token)
    return schemas.ApiResponse[SuperadminMeResponse](
        data=SuperadminMeResponse(email=admin.email),
        message=SuccessMsg.CONNEXION_SUPER_ADMIN_REUSSIE,
    )


@router.get("/me", response_model=schemas.ApiResponse[SuperadminMeResponse])
def superadmin_me(admin: mm.SuperAdmin = Depends(_require_superadmin)):
    return schemas.ApiResponse[SuperadminMeResponse](
        data=SuperadminMeResponse(email=admin.email),
    )


@router.post("/logout", response_model=schemas.ApiResponse[None])
def superadmin_logout(response: Response, _: mm.SuperAdmin = Depends(_require_superadmin)):
    response.delete_cookie("superadmin_token")
    return schemas.ApiResponse[None](message=SuccessMsg.DECONNEXION_SUPER_ADMIN_REUSSIE)


# ── Endpoints tenants ─────────────────────────────────────────────────────────

@router.get("/tenants", response_model=schemas.ApiResponse[TenantListData])
def list_tenants(_admin: mm.SuperAdmin = Depends(_require_superadmin), master_db: Session = Depends(get_master_db)):
    tenants = master_db.query(mm.Tenant).order_by(mm.Tenant.created_at.desc()).all()
    data = [
        schemas.TenantInfo(
            slug=t.slug,
            name=t.name,
            plan=t.plan.value,
            status=t.status.value,
        )
        for t in tenants
    ]
    return schemas.ApiResponse[TenantListData](
        data=TenantListData(tenants=data, total=len(data)),
    )


@router.get("/tenants/{slug}", response_model=schemas.ApiResponse[TenantDetailResponse])
def get_tenant(slug: str, _admin: mm.SuperAdmin = Depends(_require_superadmin), master_db: Session = Depends(get_master_db)):
    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' introuvable")
    data = TenantDetailResponse(
        slug=tenant.slug,
        name=tenant.name,
        plan=tenant.plan.value,
        status=tenant.status.value,
        files_path=tenant.files_path,
        created_at=tenant.created_at.isoformat(),
        expires_at=tenant.expires_at.isoformat() if tenant.expires_at else None,
    )
    return schemas.ApiResponse[TenantDetailResponse](data=data)


@router.get("/tenants/{slug}/check", response_model=schemas.ApiResponse[dict])
def check_slug_available(slug: str, _admin: mm.SuperAdmin = Depends(_require_superadmin), master_db: Session = Depends(get_master_db)):
    """Vérifie si un slug est disponible (utile pour le wizard UI)."""
    exists = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    return schemas.ApiResponse[dict](data={"available": exists is None})


@router.post(
    "/tenants",
    response_model=schemas.ApiResponse[TenantDetailResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_tenant(
    body: TenantCreateRequest,
    _admin: mm.SuperAdmin = Depends(_require_superadmin),
    master_db: Session = Depends(get_master_db),
):
    from tenant_registry import tenant_registry

    slug = body.slug or re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-")
    admin_password = body.admin_password or secrets.token_urlsafe(16)

    tenant = tenant_registry.create_tenant(
        master_db,
        name=body.name,
        slug=slug,
        plan=body.plan,
        admin_email=body.admin_email,
        admin_password=admin_password,
        demo_data=body.demo_data,
    )

    data = TenantDetailResponse(
        slug=tenant.slug,
        name=tenant.name,
        plan=tenant.plan.value,
        status=tenant.status.value,
        files_path=tenant.files_path,
        created_at=tenant.created_at.isoformat(),
        expires_at=None,
    )
    return schemas.ApiResponse[TenantDetailResponse](
        data=data,
        message=f"Tenant '{slug}' créé. Admin : {body.admin_email} / {admin_password}",
    )


@router.put("/tenants/{slug}/suspend", response_model=schemas.ApiResponse[None])
def suspend_tenant(slug: str, _admin: mm.SuperAdmin = Depends(_require_superadmin), master_db: Session = Depends(get_master_db)):
    from tenant_registry import tenant_registry

    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' introuvable")
    if tenant.status == mm.TenantStatus.SUSPENDED:
        raise HTTPException(status_code=409, detail=ErrorMsg.TENANT_DEJA_SUSPENDU)

    tenant.status = mm.TenantStatus.SUSPENDED
    master_db.commit()
    tenant_registry.invalidate(slug)
    return schemas.ApiResponse[None](message=f"Tenant '{slug}' suspendu")


@router.put("/tenants/{slug}/activate", response_model=schemas.ApiResponse[None])
def activate_tenant(slug: str, _admin: mm.SuperAdmin = Depends(_require_superadmin), master_db: Session = Depends(get_master_db)):
    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' introuvable")
    if tenant.status == mm.TenantStatus.ARCHIVED:
        raise HTTPException(status_code=409, detail=ErrorMsg.IMPOSSIBLE_DE_REACTIVER_UN_TENANT_ARCHIVE)

    tenant.status = mm.TenantStatus.ACTIVE
    master_db.commit()
    return schemas.ApiResponse[None](message=f"Tenant '{slug}' activé")
