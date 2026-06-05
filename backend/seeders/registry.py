from __future__ import annotations

from sqlalchemy.orm import Session

import models


def upsert_registry(db: Session, payload: dict, *, seed_version: int) -> models.ChartRegistry:
    code = payload["code"]
    row = db.query(models.ChartRegistry).filter(models.ChartRegistry.code == code).first()
    if not row:
        row = models.ChartRegistry(
            code=code,
            libelle=payload["libelle"],
            version=payload["version"],
            locale=payload["locale"],
            numero_pattern=payload["numero_pattern"],
            seed_version=seed_version,
            is_builtin=bool(payload.get("is_builtin", True)),
            is_active=bool(payload.get("is_active", True)),
        )
        db.add(row)
    else:
        row.libelle = payload["libelle"]
        row.version = payload["version"]
        row.locale = payload["locale"]
        row.numero_pattern = payload["numero_pattern"]
        row.is_builtin = bool(payload.get("is_builtin", True))
        row.is_active = bool(payload.get("is_active", True))
        row.seed_version = seed_version
    db.flush()
    return row

