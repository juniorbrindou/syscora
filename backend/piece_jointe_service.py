"""Service pièces jointes (Epic 7 — TICKET-163).

Stockage disque sous le répertoire uploads du tenant, nom de fichier UUID
(aucun nom client sur le disque), validation extension + magic bytes + taille.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

import models
from messages import ErrorMsg
from permissions import Permission
from tenant_file_service import tenant_file_service

MAX_SIZE_OCTETS = 10 * 1024 * 1024  # 10 Mo

ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".csv": "text/csv",
    ".txt": "text/plain",
}

# Signatures binaires attendues par extension ; None = pas de signature fiable (texte)
_MAGIC_BYTES: dict[str, list[bytes] | None] = {
    ".pdf": [b"%PDF"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".xlsx": [b"PK\x03\x04"],
    ".xls": [b"\xd0\xcf\x11\xe0"],
    ".csv": None,
    ".txt": None,
}

# Permissions requises par type d'entité parente : (lecture, écriture)
ENTITE_PERMISSIONS: dict[models.EntitePieceJointe, tuple[Permission, Permission]] = {
    models.EntitePieceJointe.FACTURE: (Permission.FACTURES_READ, Permission.FACTURES_WRITE),
    models.EntitePieceJointe.ECRITURE_GL: (Permission.GRAND_LIVRE_READ, Permission.GRAND_LIVRE_WRITE),
    models.EntitePieceJointe.DEVIS: (Permission.DEVIS_READ, Permission.DEVIS_WRITE),
    models.EntitePieceJointe.AVOIR: (Permission.FACTURES_READ, Permission.FACTURES_WRITE),
}

_ENTITE_MODELES = {
    models.EntitePieceJointe.FACTURE: lambda: models.Facture,
    models.EntitePieceJointe.ECRITURE_GL: lambda: models.EcritureGrandLivre,
    models.EntitePieceJointe.DEVIS: lambda: models.Devis,
    models.EntitePieceJointe.AVOIR: lambda: models.Avoir,
}


def get_storage_dir(tenant_slug: str | None) -> Path:
    slug = tenant_slug or "default"
    directory = tenant_file_service.get_uploads_dir(slug) / "pieces_jointes"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def parent_exists(db: Session, entite_type: models.EntitePieceJointe, entite_id: int) -> bool:
    modele = _ENTITE_MODELES[entite_type]()
    return db.query(modele).filter(modele.id == entite_id).first() is not None


def validate_fichier(nom_fichier: str, data: bytes) -> tuple[str, str]:
    """Valide extension, taille et magic bytes. Retourne (extension, mime_type)."""
    ext = Path(nom_fichier or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorMsg.EXTENSION_FICHIER_NON_AUTORISEE,
        )
    if len(data) > MAX_SIZE_OCTETS:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=ErrorMsg.FICHIER_TROP_VOLUMINEUX,
        )
    signatures = _MAGIC_BYTES[ext]
    if signatures is not None:
        if not any(data.startswith(sig) for sig in signatures):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=ErrorMsg.CONTENU_FICHIER_INCOHERENT,
            )
    return ext, ALLOWED_EXTENSIONS[ext]


def sauvegarder(
    db: Session,
    *,
    tenant_slug: str | None,
    entite_type: models.EntitePieceJointe,
    entite_id: int,
    nom_fichier: str,
    data: bytes,
    user_id: int,
) -> models.PieceJointe:
    """Écrit le fichier puis la ligne DB ; supprime le fichier si le commit échoue."""
    ext, mime_type = validate_fichier(nom_fichier, data)
    nom_stockage = f"{uuid.uuid4().hex}{ext}"
    dest = get_storage_dir(tenant_slug) / nom_stockage

    nom_affiche = Path(nom_fichier).name[:255] or f"piece_jointe{ext}"

    dest.write_bytes(data)
    piece = models.PieceJointe(
        entite_type=entite_type,
        entite_id=entite_id,
        nom_fichier=nom_affiche,
        nom_stockage=nom_stockage,
        mime_type=mime_type,
        taille_octets=len(data),
        user_id=user_id,
    )
    try:
        db.add(piece)
        db.commit()
        db.refresh(piece)
    except Exception:
        db.rollback()
        dest.unlink(missing_ok=True)
        raise
    return piece


def chemin_fichier(tenant_slug: str | None, piece: models.PieceJointe) -> Path:
    return get_storage_dir(tenant_slug) / piece.nom_stockage


def supprimer(db: Session, *, tenant_slug: str | None, piece: models.PieceJointe) -> None:
    """Supprime la ligne DB puis le fichier (l'orphelin disque est moins grave qu'une ligne morte)."""
    chemin = chemin_fichier(tenant_slug, piece)
    db.delete(piece)
    db.commit()
    chemin.unlink(missing_ok=True)
