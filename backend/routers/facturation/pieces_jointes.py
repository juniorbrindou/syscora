from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

import models
import piece_jointe_service
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db
from messages import ErrorMsg, SuccessMsg
from permissions import get_effective_permissions

router = APIRouter(prefix="/pieces-jointes", tags=["Pièces jointes"])


class PieceJointeResponse(BaseModel):
    id: int
    entite_type: models.EntitePieceJointe
    entite_id: int
    nom_fichier: str
    mime_type: str
    taille_octets: int
    user_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


def _tenant_slug(request: Request) -> str | None:
    return getattr(request.state, "tenant_slug", None)


def _check_permission(
    db: Session,
    user: models.User,
    entite_type: models.EntitePieceJointe,
    *,
    write: bool,
) -> None:
    read_perm, write_perm = piece_jointe_service.ENTITE_PERMISSIONS[entite_type]
    required = write_perm if write else read_perm
    if required not in get_effective_permissions(user, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Permission insuffisante : {required.value} requise",
        )


def _get_piece_or_404(db: Session, piece_id: int) -> models.PieceJointe:
    piece = db.query(models.PieceJointe).filter(models.PieceJointe.id == piece_id).first()
    if not piece:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.PIECE_JOINTE_INTROUVABLE)
    return piece


@router.get("/{entite_type}/{entite_id}", response_model=schemas.ApiResponse[List[PieceJointeResponse]])
def list_pieces_jointes(
    entite_type: models.EntitePieceJointe,
    entite_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_permission(db, current_user, entite_type, write=False)
    pieces = (
        db.query(models.PieceJointe)
        .filter(
            models.PieceJointe.entite_type == entite_type,
            models.PieceJointe.entite_id == entite_id,
        )
        .order_by(models.PieceJointe.created_at.desc())
        .all()
    )
    return schemas.ApiResponse(data=[PieceJointeResponse.model_validate(p) for p in pieces])


@router.post(
    "/{entite_type}/{entite_id}",
    response_model=schemas.ApiResponse[PieceJointeResponse],
    status_code=status.HTTP_201_CREATED,
)
async def upload_piece_jointe(
    entite_type: models.EntitePieceJointe,
    entite_id: int,
    file: UploadFile,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _check_permission(db, current_user, entite_type, write=True)
    if not piece_jointe_service.parent_exists(db, entite_type, entite_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.ENTITE_PARENTE_INTROUVABLE)

    data = await file.read()
    piece = piece_jointe_service.sauvegarder(
        db,
        tenant_slug=_tenant_slug(request),
        entite_type=entite_type,
        entite_id=entite_id,
        nom_fichier=file.filename or "",
        data=data,
        user_id=current_user.id,
    )
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.CREATE,
        resource_type="PieceJointe",
        resource_id=str(piece.id),
        details=f"Upload pièce jointe « {piece.nom_fichier} » sur {entite_type.value} {entite_id}",
        ip_address=get_client_ip(request),
    )
    db.commit()
    return schemas.ApiResponse(
        data=PieceJointeResponse.model_validate(piece),
        message=SuccessMsg.PIECE_JOINTE_AJOUTEE,
    )


@router.get("/{piece_id}/download")
def download_piece_jointe(
    piece_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    piece = _get_piece_or_404(db, piece_id)
    _check_permission(db, current_user, piece.entite_type, write=False)
    chemin = piece_jointe_service.chemin_fichier(_tenant_slug(request), piece)
    if not chemin.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.PIECE_JOINTE_INTROUVABLE)
    nom_assaini = piece.nom_fichier.replace('"', "").replace("\n", "").replace("\r", "")
    return FileResponse(
        path=chemin,
        media_type=piece.mime_type,
        filename=nom_assaini,
        content_disposition_type="attachment",
    )


@router.delete("/{piece_id}", response_model=schemas.ApiResponse[None])
def delete_piece_jointe(
    piece_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    piece = _get_piece_or_404(db, piece_id)
    _check_permission(db, current_user, piece.entite_type, write=True)
    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.DELETE,
        resource_type="PieceJointe",
        resource_id=str(piece.id),
        details=f"Suppression pièce jointe « {piece.nom_fichier} »",
        ip_address=get_client_ip(request),
    )
    piece_jointe_service.supprimer(db, tenant_slug=_tenant_slug(request), piece=piece)
    return schemas.ApiResponse[None](message=SuccessMsg.PIECE_JOINTE_SUPPRIMEE)
