from exceptions.base import SyscoraException
from exceptions.not_found import (
    EntiteNonTrouvee,
    EcritureNonTrouvee,
    ExerciceNonTrouve,
    FactureNonTrouvee,
    TiersNonTrouve,
    UtilisateurNonTrouve,
)
from exceptions.accounting import (
    DesequilibreEcriture,
    ExerciceCloture,
    MontantInvalide,
    PeriodeFermee,
    ReferenceDoublonnee,
)
from exceptions.auth import (
    PermissionRefusee,
    TenantInvalide,
    TokenExpire,
)

__all__ = [
    "SyscoraException",
    # not_found
    "EntiteNonTrouvee",
    "EcritureNonTrouvee",
    "ExerciceNonTrouve",
    "FactureNonTrouvee",
    "TiersNonTrouve",
    "UtilisateurNonTrouve",
    # accounting
    "DesequilibreEcriture",
    "ExerciceCloture",
    "MontantInvalide",
    "PeriodeFermee",
    "ReferenceDoublonnee",
    # auth
    "PermissionRefusee",
    "TenantInvalide",
    "TokenExpire",
]
