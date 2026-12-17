from messages import ErrorMsg, SuccessMsg
import mimetypes
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user, require_admin
from devise_service import decimales, resolve_devise, resolve_pays, symbole
from plan_compte_service import get_active_plan
from database import get_db
from tenant_file_service import tenant_file_service

router = APIRouter(prefix="/parametres-societe", tags=["Paramètres société"])

_MAX_SIZE = 2 * 1024 * 1024  # 2 Mo

_IMAGE_MIME = {"image/png", "image/jpeg", "image/webp", "image/svg+xml"}

# Les 3 variantes de logo — chacune a son propre champ DB, préfixe de fichier
# et types MIME acceptés. "logo" = logo complet (login), "logo-icon" = marque
# courte (menu réduit), "favicon" = onglet navigateur.
_VARIANTS: dict[str, dict] = {
    "logo": {
        "field": "logo_url",
        "prefix": "logo_societe",
        "allowed_mime": _IMAGE_MIME,
    },
    "logo-icon": {
        "field": "logo_icon_url",
        "prefix": "logo_icon_societe",
        "allowed_mime": _IMAGE_MIME,
    },
    "favicon": {
        "field": "favicon_url",
        "prefix": "favicon_societe",
        "allowed_mime": _IMAGE_MIME | {"image/x-icon", "image/vnd.microsoft.icon"},
    },
}


def _get_or_create_singleton(db: Session) -> models.ParametresSociete:
    parametres = db.query(models.ParametresSociete).filter(models.ParametresSociete.id == 1).first()
    if parametres:
        return parametres

    if get_active_plan(db) == models.PlanComptable.SYSCOHADA:
        parametres = models.ParametresSociete(
            id=1,
            nom="Ma Société",
            adresse="Abidjan, Côte d'Ivoire",
            rccm="",
            numero_contribuable="",
            pays="CI",
            devise="XOF",
        )
    else:
        parametres = models.ParametresSociete(
            id=1,
            nom="Syscora Demo SAS",
            adresse="12 rue de la Comptabilité\n75001 Paris",
            siret="12345678900012",
            tva_intracom="FR12345678901",
        )
    db.add(parametres)
    db.commit()
    db.refresh(parametres)
    return parametres


def _tenant_slug(request: Request) -> str:
    return getattr(request.state, "tenant_slug", None) or "default"


async def _upload_variant(kind: str, request: Request, file: UploadFile, db: Session) -> models.ParametresSociete:
    cfg = _VARIANTS[kind]
    content_type = file.content_type or ""
    if content_type not in cfg["allowed_mime"]:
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

    for old in uploads_dir.glob(f"{cfg['prefix']}.*"):
        old.unlink(missing_ok=True)

    dest = uploads_dir / f"{cfg['prefix']}{ext}"
    try:
        dest.write_bytes(data)
    except OSError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Impossible d'écrire le fichier sur le disque.",
        ) from exc

    token = f"{kind}:{uuid.uuid4()}"
    parametres = _get_or_create_singleton(db)
    setattr(parametres, cfg["field"], token)
    try:
        db.commit()
        db.refresh(parametres)
    except Exception:
        dest.unlink(missing_ok=True)
        db.rollback()
        raise

    return parametres


def _get_variant_file(kind: str, request: Request) -> Path:
    cfg = _VARIANTS[kind]
    slug = _tenant_slug(request)
    logo_file = tenant_file_service.get_current_logo_path(slug, prefix=cfg["prefix"])
    if not logo_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.AUCUN_LOGO_DEFINI)
    return logo_file


def _delete_variant(kind: str, request: Request, db: Session) -> models.ParametresSociete:
    cfg = _VARIANTS[kind]
    slug = _tenant_slug(request)
    uploads_dir = tenant_file_service.get_uploads_dir(slug)
    for old in uploads_dir.glob(f"{cfg['prefix']}.*"):
        old.unlink(missing_ok=True)

    parametres = _get_or_create_singleton(db)
    setattr(parametres, cfg["field"], None)
    db.commit()
    db.refresh(parametres)
    return parametres


@router.get("", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def get_parametres_societe(
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _get_or_create_singleton(db)
    return schemas.ApiResponse(data=schemas.ParametresSocieteResponse.model_validate(parametres))


@router.get("/contexte", response_model=schemas.ApiResponse[schemas.SocieteContexte])
def get_contexte(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """Devise, pays et plan comptable — lisible par tout utilisateur connecté."""
    parametres = _get_or_create_singleton(db)
    devise = resolve_devise(db, parametres)
    return schemas.ApiResponse(data=schemas.SocieteContexte(
        devise=devise,
        symbole=symbole(devise),
        decimales=decimales(devise),
        pays=resolve_pays(db, parametres),
        plan_comptable=get_active_plan(db).value,
    ))


@router.get("/brand", response_model=schemas.ApiResponse[schemas.BrandInfo])
def get_brand(db: Session = Depends(get_db)):
    """Nom de la société — public, utilisé sur les pages non authentifiées (login, etc.)."""
    parametres = _get_or_create_singleton(db)
    return schemas.ApiResponse(data=schemas.BrandInfo(nom=parametres.nom))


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
    parametres.rccm = payload.rccm
    parametres.numero_contribuable = payload.numero_contribuable
    parametres.pays = payload.pays
    parametres.devise = payload.devise
    parametres.logo_url = payload.logo_url
    db.commit()
    db.refresh(parametres)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.PARAMETRES_SOCIETE_MIS_A_JOUR,
    )


# ── Logo complet (wordmark, page de login) ────────────────────────────────

@router.post("/logo", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
async def upload_logo(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = await _upload_variant("logo", request, file, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_MIS_A_JOUR,
    )


@router.get("/logo")
def get_logo(request: Request):
    logo_file = _get_variant_file("logo", request)
    media_type = mimetypes.guess_type(str(logo_file))[0] or "image/png"
    return FileResponse(str(logo_file), media_type=media_type, headers={"Cache-Control": "no-store"})


@router.delete("/logo", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def delete_logo(
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _delete_variant("logo", request, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_SUPPRIME,
    )


# ── Logo court (icône, menu réduit) ────────────────────────────────────────

@router.post("/logo-icon", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
async def upload_logo_icon(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = await _upload_variant("logo-icon", request, file, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_MIS_A_JOUR,
    )


@router.get("/logo-icon")
def get_logo_icon(request: Request):
    logo_file = _get_variant_file("logo-icon", request)
    media_type = mimetypes.guess_type(str(logo_file))[0] or "image/png"
    return FileResponse(str(logo_file), media_type=media_type, headers={"Cache-Control": "no-store"})


@router.delete("/logo-icon", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def delete_logo_icon(
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _delete_variant("logo-icon", request, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_SUPPRIME,
    )


# ── Favicon (onglet navigateur) ────────────────────────────────────────────

@router.post("/favicon", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
async def upload_favicon(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = await _upload_variant("favicon", request, file, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_MIS_A_JOUR,
    )


@router.get("/favicon")
def get_favicon(request: Request):
    logo_file = _get_variant_file("favicon", request)
    media_type = mimetypes.guess_type(str(logo_file))[0] or "image/x-icon"
    return FileResponse(str(logo_file), media_type=media_type, headers={"Cache-Control": "no-store"})


@router.delete("/favicon", response_model=schemas.ApiResponse[schemas.ParametresSocieteResponse])
def delete_favicon(
    request: Request,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    parametres = _delete_variant("favicon", request, db)
    return schemas.ApiResponse(
        data=schemas.ParametresSocieteResponse.model_validate(parametres),
        message=SuccessMsg.LOGO_SUPPRIME,
    )
