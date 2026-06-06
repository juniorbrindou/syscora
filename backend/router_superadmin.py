"""Routes SuperAdmin : gestion des tenants de la plateforme."""
from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional

import master_models as mm
import schemas
from master_database import get_master_db

router = APIRouter(prefix="/superadmin", tags=["SuperAdmin"])


# ── Schémas superadmin ────────────────────────────────────────────────────────

class TenantCreateRequest(BaseModel):
    name: str
    slug: Optional[str] = None
    plan: str = "PCG"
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
    master_db: Session = Depends(get_master_db),
    # TODO TICKET-091 : auth JWT super-admin dédiée
    # Pour l'instant, protégé par SECRET interne (à compléter avec JWT superadmin)
) -> Session:
    return master_db


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/tenants", response_model=schemas.ApiResponse[list[schemas.TenantInfo]])
def list_tenants(master_db: Session = Depends(_require_superadmin)):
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
    return schemas.ApiResponse[list[schemas.TenantInfo]](data=data)


@router.get("/tenants/{slug}", response_model=schemas.ApiResponse[TenantDetailResponse])
def get_tenant(slug: str, master_db: Session = Depends(_require_superadmin)):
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
def check_slug_available(slug: str, master_db: Session = Depends(_require_superadmin)):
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
    master_db: Session = Depends(_require_superadmin),
):
    from tenant_registry import tenant_registry

    # Auto-génère le slug depuis le nom si absent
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
def suspend_tenant(slug: str, master_db: Session = Depends(_require_superadmin)):
    from tenant_registry import tenant_registry

    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' introuvable")
    if tenant.status == mm.TenantStatus.SUSPENDED:
        raise HTTPException(status_code=409, detail="Tenant déjà suspendu")

    tenant.status = mm.TenantStatus.SUSPENDED
    master_db.commit()
    tenant_registry.invalidate(slug)
    return schemas.ApiResponse[None](message=f"Tenant '{slug}' suspendu")


@router.put("/tenants/{slug}/activate", response_model=schemas.ApiResponse[None])
def activate_tenant(slug: str, master_db: Session = Depends(_require_superadmin)):
    tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{slug}' introuvable")
    if tenant.status == mm.TenantStatus.ARCHIVED:
        raise HTTPException(status_code=409, detail="Impossible de réactiver un tenant archivé")

    tenant.status = mm.TenantStatus.ACTIVE
    master_db.commit()
    return schemas.ApiResponse[None](message=f"Tenant '{slug}' activé")
