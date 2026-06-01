from typing import List
from fastapi import APIRouter, Depends
import models
import schemas
from auth import get_current_user

router = APIRouter(prefix="/menu", tags=["Menu"])

# Master list of all menu templates with roles permissions and default options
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
        "label": "Écritures analytiques",
        "order": 2,
        "uri": "/ecritures",
        "icon": "receipt",
        "ref": "ecritures",
        "roles": ["admin", "manager", "comptable"],
    },
    {
        "label": "Paramétrage",
        "order": 3,
        "icon": "settings",
        "ref": "settings",
        "roles": ["admin", "manager", "comptable"],
        "sub_menu": [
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
            }
        ]
    }
]

def build_menu_options(ref: str, role: models.RoleEnum) -> schemas.MenuOptions:
    """Computes options permissions (can_write, can_delete) based on the user's role and menu reference."""
    is_admin_or_manager = role in [models.RoleEnum.ADMIN, models.RoleEnum.MANAGER]
    is_admin = role == models.RoleEnum.ADMIN
    
    if ref in ["comptes", "axes"]:
        return schemas.MenuOptions(
            can_read=True,
            can_write=is_admin_or_manager,
            can_delete=is_admin_or_manager
        )
    elif ref == "users":
        return schemas.MenuOptions(
            can_read=is_admin,
            can_write=is_admin,
            can_delete=is_admin
        )
    elif ref == "ecritures":
        return schemas.MenuOptions(
            can_read=True,
            can_write=True,
            can_delete=False
        )
    
    # Defaults (like dashboard or categories)
    return schemas.MenuOptions(
        can_read=True,
        can_write=False,
        can_delete=False
    )

def filter_menu_for_role(menus: list, role: models.RoleEnum) -> List[schemas.MenuItem]:
    """Filters menus and computes their options recursively according to user role."""
    filtered = []
    role_str = role.value
    
    for item in menus:
        # Check if the role is allowed to access this menu item
        if role_str not in item.get("roles", []):
            continue
            
        sub_menu_list = None
        if "sub_menu" in item:
            # Recursively filter sub-menus
            sub_menu_list = filter_menu_for_role(item["sub_menu"], role)
            # If a parent menu has a sub_menu, but all sub_menus are filtered out and it has no URI, skip it
            if not sub_menu_list and not item.get("uri"):
                continue

        options = build_menu_options(item["ref"], role)
        
        menu_item = schemas.MenuItem(
            label=item["label"],
            uri=item.get("uri"),
            icon=item["icon"],
            ref=item["ref"],
            options=options,
            sub_menu=sub_menu_list if sub_menu_list else None
        )
        filtered.append(menu_item)
        
    return filtered


@router.get("", response_model=schemas.ApiResponse[List[schemas.MenuItem]])
def get_menu(current_user: models.User = Depends(get_current_user)):
    """Exposes the filtered role-based menu representation for the authenticated user."""
    filtered = filter_menu_for_role(MASTER_MENUS, current_user.role)
    return schemas.ApiResponse[List[schemas.MenuItem]](data=filtered)
