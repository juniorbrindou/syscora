"""
Service centralisé d'audit applicatif.

Par défaut, ``log_audit`` ne fait qu'un ``flush()`` : l'appelant doit
``db.commit()`` pour persister l'entrée avec le reste de la transaction métier.
Si l'audit est la seule écriture (ex. login sans autre changement), appeler
``db.commit()`` juste après ``log_audit``, ou passer ``commit=True``.

En cas d'échec métier après ``log_audit`` sans commit, un rollback annule
aussi l'entrée d'audit — comportement souhaité pour la cohérence transactionnelle.
"""
from __future__ import annotations

from fastapi import Request
from sqlalchemy.orm import Session

from models import ActionAudit, AuditLog


def get_client_ip(request: Request) -> str | None:
    """Extrait l'adresse IP client (X-Forwarded-For ou connexion directe)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def log_audit(
    db: Session,
    *,
    user_id: int | None,
    action: ActionAudit,
    resource_type: str,
    resource_id: str | None = None,
    details: str | None = None,
    ip_address: str | None = None,
    commit: bool = False,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    if commit:
        db.commit()
    return entry
