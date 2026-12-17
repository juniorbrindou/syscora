"""Modèles ORM pour la base de données MASTER (registre des tenants)."""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Enum, Float, ForeignKey, Integer,
    String, Text, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class MasterBase(DeclarativeBase):
    pass


class TenantStatus(str, enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    ARCHIVED = "archived"


class TenantPlan(str, enum.Enum):
    PCG = "PCG"
    SYSCOHADA = "SYSCOHADA"


class Tenant(MasterBase):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(63), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[TenantStatus] = mapped_column(
        Enum(TenantStatus), default=TenantStatus.ACTIVE, nullable=False
    )
    plan: Mapped[TenantPlan] = mapped_column(
        Enum(TenantPlan), default=TenantPlan.SYSCOHADA, nullable=False
    )
    db_url: Mapped[str] = mapped_column(String(500))
    files_path: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    configs: Mapped[list[TenantConfig]] = relationship(
        "TenantConfig", back_populates="tenant", cascade="all, delete-orphan"
    )
    user_maps: Mapped[list[UserTenantMap]] = relationship(
        "UserTenantMap", back_populates="tenant", cascade="all, delete-orphan"
    )


class TenantConfig(MasterBase):
    """Paires clé/valeur de configuration par tenant."""
    __tablename__ = "tenant_config"
    __table_args__ = (UniqueConstraint("tenant_id", "key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(Integer, ForeignKey("tenants.id"), index=True)
    key: Mapped[str] = mapped_column(String(100))
    value: Mapped[str] = mapped_column(Text)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="configs")


class SuperAdmin(MasterBase):
    """Opérateurs de la plateforme — séparés des users métier."""
    __tablename__ = "superadmins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class UserTenantMap(MasterBase):
    """Table de routing login : email → tenant(s) accessibles."""
    __tablename__ = "user_tenant_map"
    __table_args__ = (UniqueConstraint("email", "tenant_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    tenant_slug: Mapped[str] = mapped_column(String(63), ForeignKey("tenants.slug"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="user_maps")


class AdminOperationLog(MasterBase):
    """Audit des opérations CLI/UI super-admin."""
    __tablename__ = "admin_operations_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    operation: Mapped[str] = mapped_column(String(100))
    tenant_slug: Mapped[str | None] = mapped_column(String(63), nullable=True, index=True)
    performed_by: Mapped[str] = mapped_column(String(255))
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class BackupLog(MasterBase):
    """Historique des backups par tenant."""
    __tablename__ = "backup_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_slug: Mapped[str] = mapped_column(String(63), index=True)
    backup_path: Mapped[str] = mapped_column(String(500))
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
