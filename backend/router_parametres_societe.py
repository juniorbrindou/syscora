from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import models
import schemas
from auth import require_admin
from database import get_db

router = APIRouter(prefix="/parametres-societe", tags=["Paramètres société"])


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
        message="Paramètres société mis à jour",
    )
