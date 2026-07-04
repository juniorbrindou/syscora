from messages import ErrorMsg, SuccessMsg
import mimetypes
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

import models
import schemas
from auth import require_admin
from database import get_db
from tenant_file_service import tenant_file_service

router = APIRouter(prefix="/parametres-societe", tags=["Paramètres société"])

_ALLOWED_MIME = {"image/png", "image/jpeg", "image/webp", "image/svg+xml"}
_MAX_SIZE = 2 * 1024 * 1024  # 2 Mo


def _get_or_create_singleton(db: Session) -> models.ParametresSociete:
    parametres = db.query(models.ParametresSociete).filter(models.ParametresSociete.id == 1).first()
    if parametres:
        return parametres

    parametres = models.ParametresSociete(
        id=1,
        nom="Syscora Demo SAS",
        adresse="12 rue de la Comptabilité\n75001 Paris",
        siret="12345678900012",
        tva_intracom="FR12345678901",
        logo_url=None,
    )
    db.add(parametres)
    db.commit()
    db.refresh(parametres)
    return parametres


def _logo_path(slug: str, ext: str) -> Path:
    return tenant_file_service.get_uploads_dir(slug) / f"logo_societe{ext}"


def _tenant_slug(request: Request) -> str:
    return getattr(request.state, "tenant_slug", None) or "default"


@router.get("", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def get_parametres_societe(
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _get_or_create_singleton(db)
    return schemas.ApiResponse(data=schemas.ParametresSocieteResponse.model_validate(parametres))


@router.put("", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def upsert_parametres_societe(
    payload: schemas.ParametresSocieteUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _get_or_create_singleton(db)
    parametres.nom = payload.nom
    parametres.adresse = payload.adresse
    parametres.siret = payload.siret
    parametres.tva_intracom = payload.tva_intracom
    parametres.logo_url = payload.logo_url
    db.commit()
    db.refresh(parametres)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.PARAMETRES_SOCIETE_MIS_A_JOUR,
    )


@router.post("/logo", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
async def upload_logo(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    content_type = file.content_type or ""
    if content_type not in _ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=ErrorMsg.FORMAT_NON_SUPPORTE_UTILISEZ_PNG_JPG_WEBP_OU,
        )

    data = await file.read()
    if len(data) > _MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=ErrorMsg.LE_LOGO_NE_DOIT_PAS_DEPASSER_2_MO,
        )

    ext = mimetypes.guess_extension(content_type) or Path(file.filename or "logo.png").suffix
    ext = {".jpe": ".jpg", ".jpeg": ".jpg"}.get(ext, ext)

    slug = _tenant_slug(request)
    uploads_dir = tenant_file_service.get_uploads_dir(slug)
    uploads_dir.mkdir(parents=True, exist_ok=True)

    for old in uploads_dir.glob("logo_societe.*"):
        old.unlink(missing_ok=True)

    dest = _logo_path(slug, ext)
    try:
        dest.write_bytes(data)
    except OSError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Impossible d'écrire le logo sur le disque.",
        ) from exc

    logo_token = f"logo:{uuid.uuid4()}"
    parametres = _get_or_create_singleton(db)
    parametres.logo_url = logo_token
    try:
        db.commit()
        db.refresh(parametres)
    except Exception:
        dest.unlink(missing_ok=True)
        db.rollback()
        raise

    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_MIS_A_JOUR,
    )


@router.get("/logo")
def get_logo(
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    slug = _tenant_slug(request)
    uploads_dir = tenant_file_service.get_uploads_dir(slug)
    matches = list(uploads_dir.glob("logo_societe.*")) if uploads_dir.exists() else []
    if not matches:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.AUCUN_LOGO_DEFINI)
    logo_file = max(matches, key=lambda p: p.stat().st_mtime)
    media_type = mimetypes.guess_type(str(logo_file))[0] or "image/png"
    return FileResponse(
        str(logo_file),
        media_type=media_type,
        headers={"Cache-Control": "no-store"},
    )


@router.delete("/logo", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def delete_logo(
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    slug = _tenant_slug(request)
    uploads_dir = tenant_file_service.get_uploads_dir(slug)
    for old in uploads_dir.glob("logo_societe.*"):
        old.unlink(missing_ok=True)

    parametres = _get_or_create_singleton(db)
    parametres.logo_url = None
    db.commit()
    db.refresh(parametres)

    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_SUPPRIME,
    )
