from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user
from database import get_db
from permissions import Permission, get_effective_permissions

router = APIRouter(prefix="/menu", tags=["Menu"])

_MENU_READ_PERMISSION: dict[str, Permission] = {
    "dashboard":           Permission.DASHBOARD_READ,
    "comptabilite":        Permission.GRAND_LIVRE_READ,
    "grand-livre":         Permission.GRAND_LIVRE_READ,
    "lettrage":            Permission.GRAND_LIVRE_READ,
    "ecritures":           Permission.ECRITURES_READ,
    "tiers":               Permission.TIERS_READ,
    "facturation":         Permission.FACTURES_READ,
    "factures":            Permission.FACTURES_READ,
    "devis":               Permission.DEVIS_READ,
    "articles":            Permission.ARTICLES_READ,
    "factures-recurrentes": Permission.FACTURES_READ,
    "avoirs":              Permission.FACTURES_READ,
    "relances":            Permission.FACTURES_READ,
    "budget":              Permission.BUDGETS_READ,
    "budgets":             Permission.BUDGETS_READ,
    "tresorerie":          Permission.TRESORERIE_READ,
    "periodes":            Permission.PERIODES_READ,
    "rapports":            Permission.RAPPORTS_READ,
    "rapports-comptables": Permission.RAPPORTS_READ,
    "rapports-analytiques": Permission.RAPPORTS_READ,
    "settings":            Permission.COMPTES_READ,
    "pcg":                 Permission.PCG_READ,
    "comptes":             Permission.COMPTES_READ,
    "axes":                Permission.AXES_READ,
    "users":               Permission.USERS_READ,
    "audit":               Permission.AUDIT_READ,
    "parametres-societe":  Permission.USERS_READ,
    "sections":            Permission.ANALYTIQUE_READ,
    "exercices":           Permission.EXERCICE_READ,
}

_MENU_WRITE_PERMISSION: dict[str, Permission] = {
    "grand-livre": Permission.GRAND_LIVRE_WRITE,
    "lettrage":    Permission.GRAND_LIVRE_WRITE,
    "ecritures":   Permission.ECRITURES_WRITE,
    "tiers":       Permission.TIERS_WRITE,
    "factures":    Permission.FACTURES_WRITE,
    "devis":       Permission.DEVIS_WRITE,
    "articles":    Permission.ARTICLES_WRITE,
    "factures-recurrentes": Permission.FACTURES_WRITE,
    "avoirs":      Permission.FACTURES_WRITE,
    "relances":    Permission.FACTURES_WRITE,
    "budgets":     Permission.BUDGETS_WRITE,
    "tresorerie":  Permission.TRESORERIE_WRITE,
    "periodes":    Permission.PERIODES_WRITE,
    "pcg":         Permission.PCG_WRITE,
    "comptes":     Permission.COMPTES_WRITE,
    "axes":        Permission.AXES_WRITE,
    "sections":    Permission.ANALYTIQUE_WRITE,
    "parametres-societe": Permission.USERS_WRITE,
    "users":       Permission.USERS_WRITE,
    "exercices":   Permission.EXERCICE_WRITE,
}

_MENU_DELETE_PERMISSION: dict[str, Permission] = {
    "ecritures": Permission.ECRITURES_DELETE,
    "comptes":   Permission.COMPTES_DELETE,
    "axes":      Permission.AXES_DELETE,
    "tiers":     Permission.TIERS_DELETE,
    "factures":  Permission.FACTURES_DELETE,
    "devis":     Permission.DEVIS_DELETE,
    "articles":  Permission.ARTICLES_DELETE,
}

MASTER_MENUS = [
    {
        "label": "Tableau de bord",
        "order": 1,
        "uri": "/dashboard",
        "icon": "dashboard",
        "ref": "dashboard",
    },
    {
        "label": "Comptabilité",
        "order": 2,
        "icon": "book",
        "ref": "comptabilite",
        "sub_menu": [
            {
                "label": "Grand Livre",
                "uri": "/grand-livre",
                "icon": "list-ordered",
                "ref": "grand-livre"
            },
            {
                "label": "Lettrage",
                "uri": "/lettrage",
                "icon": "list-ordered",
                "ref": "lettrage"
            },
            {
                "label": "Écritures analytiques",
                "uri": "/ecritures",
                "icon": "receipt",
                "ref": "ecritures"
            },
            {
                "label": "Règles répartition",
                "uri": "/regles-repartition",
                "icon": "chart-pie",
                "ref": "regles-repartition"
            },
            {
                "label": "Tiers",
                "uri": "/tiers",
                "icon": "users",
                "ref": "tiers"
            },
        ],
    },
    {
        "label": "Facturation",
        "order": 3,
        "icon": "file-invoice",
        "ref": "facturation",
        "sub_menu": [
            {
                "label": "Devis",
                "uri": "/devis",
                "icon": "file-chart",
                "ref": "devis"
            },
            {
                "label": "Factures",
                "uri": "/factures",
                "icon": "receipt",
                "ref": "factures"
            },
            {
                "label": "Factures récurrentes",
                "uri": "/factures-recurrentes",
                "icon": "calendar",
                "ref": "factures-recurrentes"
            },
            {
                "label": "Articles",
                "uri": "/articles",
                "icon": "list",
                "ref": "articles"
            },
            {
                "label": "Avoirs",
                "uri": "/avoirs",
                "icon": "receipt",
                "ref": "avoirs"
            },
            {
                "label": "Relances clients",
                "uri": "/relances",
                "icon": "users",
                "ref": "relances"
            },
        ],
    },
    {
        "label": "Budget",
        "order": 4,
        "icon": "target",
        "ref": "budget",
        "sub_menu": [
            {
                "label": "Suivi budgétaire",
                "uri": "/budgets",
                "icon": "chart-bar",
                "ref": "budgets"
            },
        ],
    },
    {
        "label": "Trésorerie",
        "order": 5,
        "uri": "/tresorerie",
        "icon": "landmark",
        "ref": "tresorerie",
    },
    {
        "label": "Rapports",
        "order": 6,
        "icon": "chart-pie",
        "ref": "rapports",
        "sub_menu": [
            {
                "label": "Balance & Résultat",
                "uri": "/rapports",
                "icon": "file-chart",
                "ref": "rapports-comptables"
            },
            {
                "label": "Rapports analytiques",
                "uri": "/rapports-analytiques",
                "icon": "chart-pie",
                "ref": "rapports-analytiques"
            },
        ],
    },
    {
        "label": "Paramétrage",
        "order": 7,
        "uri": "/settings",
        "icon": "settings",
        "ref": "settings",
        "sub_menu": [
            {
                "label": "Plan Comptable (PCG)",
                "uri": "/settings/pcg",
                "icon": "list",
                "ref": "pcg"
            },
            {
                "label": "Périodes comptables",
                "uri": "/settings/periodes",
                "icon": "calendar",
                "ref": "periodes"
            },
            {
                "label": "Exercices & clôture",
                "uri": "/settings/exercices",
                "icon": "calendar",
                "ref": "exercices"
            },
            {
                "label": "Comptes analytiques",
                "uri": "/settings/comptes",
                "icon": "list",
                "ref": "comptes"
            },
            {
                "label": "Axes analytiques",
                "uri": "/settings/axes",
                "icon": "category",
                "ref": "axes"
            },
            {
                "label": "Sections analytiques",
                "uri": "/settings/sections",
                "icon": "category",
                "ref": "sections"
            },
            {
                "label": "Paramètres société",
                "uri": "/settings/parametres-societe",
                "icon": "settings",
                "ref": "parametres-societe"
            },
            {
                "label": "Utilisateurs",
                "uri": "/settings/users",
                "icon": "users",
                "ref": "users"
            },
            {
                "label": "Journal d'audit",
                "uri": "/settings/audit",
                "icon": "list-ordered",
                "ref": "audit"
            },
        ],
    },
]


def _build_menu_options(ref: str, effective: set[Permission]) -> schemas.MenuOptions:
    write_perm  = _MENU_WRITE_PERMISSION.get(ref)
    delete_perm = _MENU_DELETE_PERMISSION.get(ref)
    return schemas.MenuOptions(
        can_read=True,
        can_write=write_perm in effective if write_perm else False,
        can_delete=delete_perm in effective if delete_perm else False,
    )


def _filter_menu(menus: list, effective: set[Permission]) -> List[schemas.MenuItem]:
    result = []
    for item in menus:
        read_perm = _MENU_READ_PERMISSION.get(item["ref"])
        if read_perm and read_perm not in effective:
            continue

        sub_menu_list = None
        if "sub_menu" in item:
            sub_menu_list = _filter_menu(item["sub_menu"], effective)
            if not sub_menu_list and not item.get("uri"):
                continue

        result.append(schemas.MenuItem(
            label=item["label"],
            uri=item.get("uri"),
            icon=item["icon"],
            ref=item["ref"],
            options=_build_menu_options(item["ref"], effective),
            sub_menu=sub_menu_list if sub_menu_list else None,
        ))
    return result


@router.get("", response_model=schemas.ApiResponse[List[schemas.MenuItem]])
def get_menu(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    effective = get_effective_permissions(current_user, db)
    sorted_menus = sorted(MASTER_MENUS, key=lambda x: x.get('order', 999))
    return schemas.ApiResponse[List[schemas.MenuItem]](data=_filter_menu(sorted_menus, effective))
