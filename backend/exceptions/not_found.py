from exceptions.base import SyscoraException


class EntiteNonTrouvee(SyscoraException):
    status_code = 404
    error_code = "NOT_FOUND"


class UtilisateurNonTrouve(EntiteNonTrouvee): ...


class FactureNonTrouvee(EntiteNonTrouvee): ...


class EcritureNonTrouvee(EntiteNonTrouvee): ...


class ExerciceNonTrouve(EntiteNonTrouvee): ...


class TiersNonTrouve(EntiteNonTrouvee): ...
