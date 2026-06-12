"""Façade — réexpose les fonctions publiques des sous-services pour préserver les imports existants."""
from services.facturation_calcul import (
    AUTO_CREATE_AUXILIAIRE,
    creer_comptes_auxiliaires_tiers,
)
from services.facturation_validation import (
    verifier_prerequis as _verifier_prerequis,
)
from services.gl_posting import (
    generer_ecritures_comptables,
    generer_ecriture_avoir,
    supprimer_ecriture_facture,
    trouver_facture_par_ecriture,
)

__all__ = [
    "AUTO_CREATE_AUXILIAIRE",
    "creer_comptes_auxiliaires_tiers",
    "generer_ecritures_comptables",
    "generer_ecriture_avoir",
    "supprimer_ecriture_facture",
    "trouver_facture_par_ecriture",
]
