from typing import List
from fastapi import APIRouter, Depends
import models
import schemas
from auth import get_current_user

router = APIRouter(prefix="/menu", tags=["Menu"])

MASTER_MENUS = [
    {
        "label": "Tableau de bord",
        "order": 1,
        "uri": "/dashboard",
        "icon": "dashboard",
        "ref": "dashboard",
        "roles": ["admin", "manager", "comptable"],
    },
    {
        "label": "Comptabilité",
        "order": 2,
        "icon": "book",
        "ref": "comptabilite",
        "roles": ["admin", "manager", "comptable"],
        "sub_menu": [
            {
                "label": "Grand Livre",
                "uri": "/grand-livre",
                "icon": "list-ordered",
                "ref": "grand-livre",
                "roles": ["admin", "manager", "comptable"],
            },
            {
                "label": "Écritures analytiques",
                "uri": "/ecritures",
                "icon": "receipt",
                "ref": "ecritures",
                "roles": ["admin", "manager", "comptable"],
            },
            {
                "label": "Tiers",
                "uri": "/tiers",
                "icon": "users",
                "ref": "tiers",
                "roles": ["admin", "manager", "comptable"],
            },
        ],
    },
    {
        "label": "Facturation",
        "order": 3,
        "icon": "file-invoice",
        "ref": "facturation",
        "roles": ["admin", "manager", "comptable"],
        "sub_menu": [
            {
                "label": "Factures",
                "uri": "/factures",
                "icon": "receipt",
                "ref": "factures",
                "roles": ["admin", "manager", "comptable"],
            },
        ],
    },
    {
        "label": "Budget",
        "order": 4,
        "icon": "target",
        "ref": "budget",
        "roles": ["admin", "manager"],
        "sub_menu": [
            {
                "label": "Suivi budgétaire",
                "uri": "/budgets",
                "icon": "chart-bar",
                "ref": "budgets",
                "roles": ["admin", "manager"],
            },
        ],
    },
    {
        "label": "Rapports",
        "order": 5,
        "icon": "chart-pie",
        "ref": "rapports",
        "roles": ["admin", "manager", "comptable"],
        "sub_menu": [
            {
                "label": "Balance & Résultat",
                "uri": "/rapports",
                "icon": "file-chart",
                "ref": "rapports-comptables",
                "roles": ["admin", "manager", "comptable"],
            },
        ],
    },
    {
        "label": "Paramétrage",
        "order": 6,
        "icon": "settings",
        "ref": "settings",
        "roles": ["admin", "manager", "comptable"],
        "sub_menu": [
            {
                "label": "Plan Comptable (PCG)",
                "uri": "/pcg",
                "icon": "list",
                "ref": "pcg",
                "roles": ["admin", "manager", "comptable"],
            },
            {
                "label": "Comptes analytiques",
                "uri": "/comptes",
                "icon": "list",
                "ref": "comptes",
                "roles": ["admin", "manager", "comptable"],
            },
            {
                "label": "Axes analytiques",
                "uri": "/axes",
                "icon": "category",
                "ref": "axes",
                "roles": ["admin", "manager", "comptable"],
            },
            {
                "label": "Utilisateurs",
                "uri": "/users",
                "icon": "users",
                "ref": "users",
                "roles": ["admin"],
            },
        ],
    },
]


def build_menu_options(ref: str, role: models.RoleEnum) -> schemas.MenuOptions:
    is_admin = role == models.RoleEnum.ADMIN
    is_admin_or_manager = role in [models.RoleEnum.ADMIN, models.RoleEnum.MANAGER]

    write_refs = {"comptes", "axes", "grand-livre", "ecritures", "tiers", "factures", "budgets", "pcg"}
    admin_only_refs = {"users"}

    return schemas.MenuOptions(
        can_read=True,
        can_write=is_admin if ref in admin_only_refs else (True if ref in write_refs else is_admin_or_manager),
        can_delete=is_admin,
    )


def filter_menu_for_role(menus: list, role: models.RoleEnum) -> List[schemas.MenuItem]:
    filtered = []
    role_str = role.value
    for item in menus:
        if role_str not in item.get("roles", []):
            continue
        sub_menu_list = None
        if "sub_menu" in item:
            sub_menu_list = filter_menu_for_role(item["sub_menu"], role)
            if not sub_menu_list and not item.get("uri"):
                continue
        options = build_menu_options(item["ref"], role)
        menu_item = schemas.MenuItem(
            label=item["label"],
            uri=item.get("uri"),
            icon=item["icon"],
            ref=item["ref"],
            options=options,
            sub_menu=sub_menu_list if sub_menu_list else None,
        )
        filtered.append(menu_item)
    return filtered


@router.get("", response_model=schemas.ApiResponse[List[schemas.MenuItem]])
def get_menu(current_user: models.User = Depends(get_current_user)):
    filtered = filter_menu_for_role(MASTER_MENUS, current_user.role)
    return schemas.ApiResponse[List[schemas.MenuItem]](data=filtered)
