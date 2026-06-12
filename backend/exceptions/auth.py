from exceptions.base import SyscoraException


class PermissionRefusee(SyscoraException):
    status_code = 403
    error_code = "PERMISSION_DENIED"


class TokenExpire(SyscoraException):
    status_code = 401
    error_code = "TOKEN_EXPIRED"


class TenantInvalide(SyscoraException):
    status_code = 403
    error_code = "TENANT_INVALID"
