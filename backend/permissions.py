import enum

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

import models
from database import get_db
from auth import get_current_user

# SEC-014 : l'autorisation repose sur PermissionChecker (rôle + permissions).
# Les routes /{id} ne vérifient pas l'ownership objet individuel (modèle mono-tenant).


class Permission(str, enum.Enum):
    DASHBOARD_READ    = "dashboard.read"
    ECRITURES_READ    = "ecritures.read"
    ECRITURES_WRITE   = "ecritures.write"
    ECRITURES_DELETE  = "ecritures.delete"
    COMPTES_READ      = "comptes.read"
    COMPTES_WRITE     = "comptes.write"
    COMPTES_DELETE    = "comptes.delete"
    AXES_READ         = "axes.read"
    AXES_WRITE        = "axes.write"
    AXES_DELETE       = "axes.delete"
    GRAND_LIVRE_READ  = "grand_livre.read"
    GRAND_LIVRE_WRITE = "grand_livre.write"
    TIERS_READ        = "tiers.read"
    TIERS_WRITE       = "tiers.write"
    TIERS_DELETE      = "tiers.delete"
    FACTURES_READ     = "factures.read"
    FACTURES_WRITE    = "factures.write"
    FACTURES_DELETE   = "factures.delete"
    BUDGETS_READ      = "budgets.read"
    BUDGETS_WRITE     = "budgets.write"
    TRESORERIE_READ   = "tresorerie.read"
    TRESORERIE_WRITE  = "tresorerie.write"
    PERIODES_READ     = "periodes.read"
    PERIODES_WRITE    = "periodes.write"
    RAPPORTS_READ     = "rapports.read"
    PCG_READ          = "pcg.read"
    PCG_WRITE         = "pcg.write"
    ANALYTIQUE_READ   = "analytique.read"
    ANALYTIQUE_WRITE  = "analytique.write"
    USERS_READ        = "users.read"
    USERS_WRITE       = "users.write"
    AUDIT_READ        = "audit.read"
    EXERCICE_READ     = "exercice.read"
    EXERCICE_WRITE    = "exercice.write"
    EXERCICE_CLOTURE  = "exercice.cloture"
    EXPORT_READ       = "export.read"
    ARTICLES_READ     = "articles.read"
    ARTICLES_WRITE    = "articles.write"
    ARTICLES_DELETE   = "articles.delete"
    DEVIS_READ        = "devis.read"
    DEVIS_WRITE       = "devis.write"
    DEVIS_DELETE      = "devis.delete"


ROLE_PERMISSIONS: dict[models.RoleEnum, set[Permission]] = {
    models.RoleEnum.ADMIN: set(Permission),
    models.RoleEnum.COMPTABLE: {
        Permission.DASHBOARD_READ,
        Permission.ECRITURES_READ,   Permission.ECRITURES_WRITE,  Permission.ECRITURES_DELETE,
        Permission.COMPTES_READ,     Permission.COMPTES_WRITE,    Permission.COMPTES_DELETE,
        Permission.AXES_READ,        Permission.AXES_WRITE,       Permission.AXES_DELETE,
        Permission.GRAND_LIVRE_READ, Permission.GRAND_LIVRE_WRITE,
        Permission.TIERS_READ,       Permission.TIERS_WRITE,      Permission.TIERS_DELETE,
        Permission.FACTURES_READ,    Permission.FACTURES_WRITE,
        Permission.BUDGETS_READ,
        Permission.TRESORERIE_READ,  Permission.TRESORERIE_WRITE,
        Permission.PERIODES_READ,
        Permission.RAPPORTS_READ,
        Permission.PCG_READ,
        Permission.ANALYTIQUE_READ,  Permission.ANALYTIQUE_WRITE,
        Permission.EXERCICE_READ,    Permission.EXERCICE_WRITE,   Permission.EXERCICE_CLOTURE,
        Permission.EXPORT_READ,
        Permission.ARTICLES_READ,    Permission.ARTICLES_WRITE,
        Permission.DEVIS_READ,       Permission.DEVIS_WRITE,
    },
    models.RoleEnum.MANAGER: {
        Permission.DASHBOARD_READ,
        Permission.ECRITURES_READ,
        Permission.COMPTES_READ,
        Permission.AXES_READ,
        Permission.GRAND_LIVRE_READ,
        Permission.TIERS_READ,    Permission.TIERS_WRITE,
        Permission.FACTURES_READ, Permission.FACTURES_WRITE,
        Permission.BUDGETS_READ,  Permission.BUDGETS_WRITE,
        Permission.TRESORERIE_READ,
        Permission.PERIODES_READ,
        Permission.RAPPORTS_READ,
        Permission.PCG_READ,
        Permission.ANALYTIQUE_READ,
        Permission.EXERCICE_READ,
        Permission.EXPORT_READ,
        Permission.ARTICLES_READ,
        Permission.DEVIS_READ,
    },
}


def get_effective_permissions(user: models.User, db: Session) -> set[Permission]:
    perms = set(ROLE_PERMISSIONS.get(user.role, set()))
    overrides = (
        db.query(models.UserPermission)
        .filter(models.UserPermission.user_id == user.id)
        .all()
    )
    for override in overrides:
        try:
            perm = Permission(override.permission)
        except ValueError:
            continue
        if override.granted:
            perms.add(perm)
        else:
            perms.discard(perm)
    return perms


class PermissionChecker:
    """FastAPI dependency : vérifie que l'utilisateur courant possède toutes les permissions requises."""

    def __init__(self, *required: Permission):
        self.required = required

    def __call__(
        self,
        current_user: models.User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> models.User:
        effective = get_effective_permissions(current_user, db)
        for perm in self.required:
            if perm not in effective:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission insuffisante : {perm.value} requise",
                )
        return current_user
