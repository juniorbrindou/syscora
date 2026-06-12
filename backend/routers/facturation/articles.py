from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from messages import ErrorMsg, SuccessMsg
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/articles", tags=["Articles"])

_require_read = PermissionChecker(Permission.ARTICLES_READ)
_require_write = PermissionChecker(Permission.ARTICLES_WRITE)
_require_delete = PermissionChecker(Permission.ARTICLES_DELETE)


def _get_article_or_404(db: Session, article_id: int) -> models.Article:
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.ARTICLE_INTROUVABLE)
    return article


def _validate_refs(db: Session, taux_tva_id: int | None, compte_produit_id: int | None) -> None:
    if taux_tva_id is not None:
        if not db.query(models.TauxTVA).filter(models.TauxTVA.id == taux_tva_id).first():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=ErrorMsg.TAUX_TVA_INTROUVABLE_OU_INACTIF,
            )
    if compte_produit_id is not None:
        compte = (
            db.query(models.CompteGeneral)
            .filter(models.CompteGeneral.id == compte_produit_id)
            .first()
        )
        if not compte:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ErrorMsg.COMPTE_INTROUVABLE)
        if not compte.numero.startswith("7"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=ErrorMsg.COMPTE_PRODUIT_DOIT_ETRE_CLASSE_7,
            )


def _article_est_reference(db: Session, article_id: int) -> bool:
    if hasattr(models, "LigneDevis"):
        if db.query(models.LigneDevis).filter(models.LigneDevis.article_id == article_id).first():
            return True
    if hasattr(models, "LigneFactureRecurrente"):
        if (
            db.query(models.LigneFactureRecurrente)
            .filter(models.LigneFactureRecurrente.article_id == article_id)
            .first()
        ):
            return True
    return False


@router.get("", response_model=schemas.PaginatedResponse[schemas.ArticleResponse])
def list_articles(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    type: models.TypeArticle = Query(None),
    actif: bool = Query(None),
    search: str = Query(None),
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    q = db.query(models.Article).order_by(models.Article.code)
    if type:
        q = q.filter(models.Article.type == type)
    if actif is not None:
        q = q.filter(models.Article.is_active == actif)
    if search:
        q = q.filter(
            models.Article.code.ilike(f"%{search}%") |
            models.Article.designation.ilike(f"%{search}%")
        )
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse[schemas.ArticleResponse](
        data=[schemas.ArticleResponse.model_validate(a) for a in items],
        meta=schemas.PaginationMeta(total=total, skip=skip, limit=limit),
    )


@router.get("/{article_id}", response_model=schemas.ApiResponse[schemas.ArticleResponse])
def get_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_read),
):
    article = _get_article_or_404(db, article_id)
    return schemas.ApiResponse(data=schemas.ArticleResponse.model_validate(article))


@router.post("", response_model=schemas.ApiResponse[schemas.ArticleResponse], status_code=status.HTTP_201_CREATED)
def create_article(
    data: schemas.ArticleCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    if db.query(models.Article).filter(models.Article.code == data.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=ErrorMsg.CE_CODE_ARTICLE_EXISTE_DEJA)
    _validate_refs(db, data.taux_tva_id, data.compte_produit_id)

    article = models.Article(**data.model_dump())
    db.add(article)
    db.commit()
    db.refresh(article)
    return schemas.ApiResponse(
        data=schemas.ArticleResponse.model_validate(article),
        message=SuccessMsg.ARTICLE_CREE,
    )


@router.put("/{article_id}", response_model=schemas.ApiResponse[schemas.ArticleResponse])
def update_article(
    article_id: int,
    data: schemas.ArticleUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_write),
):
    article = _get_article_or_404(db, article_id)
    updates = data.model_dump(exclude_none=True)
    _validate_refs(db, updates.get("taux_tva_id"), updates.get("compte_produit_id"))
    for field, value in updates.items():
        setattr(article, field, value)
    db.commit()
    db.refresh(article)
    return schemas.ApiResponse(
        data=schemas.ArticleResponse.model_validate(article),
        message=SuccessMsg.ARTICLE_MIS_A_JOUR,
    )


@router.delete("/{article_id}", response_model=schemas.ApiResponse[None])
def delete_article(
    article_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(_require_delete),
):
    article = _get_article_or_404(db, article_id)
    if _article_est_reference(db, article_id):
        article.is_active = False
        db.commit()
        return schemas.ApiResponse[None](message=SuccessMsg.ARTICLE_DESACTIVE)
    db.delete(article)
    db.commit()
    return schemas.ApiResponse[None](message=SuccessMsg.ARTICLE_SUPPRIME)
