from exceptions.base import SyscoraException


class ExerciceCloture(SyscoraException):
    status_code = 409
    error_code = "EXERCICE_CLOTURE"


class DesequilibreEcriture(SyscoraException):
    status_code = 422
    error_code = "DESEQUILIBRE_ECRITURE"


class PeriodeFermee(SyscoraException):
    status_code = 409
    error_code = "PERIODE_FERMEE"


class MontantInvalide(SyscoraException):
    status_code = 422
    error_code = "MONTANT_INVALIDE"


class ReferenceDoublonnee(SyscoraException):
    status_code = 409
    error_code = "REFERENCE_DOUBLONNEE"
