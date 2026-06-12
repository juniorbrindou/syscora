from typing import Any, Generic, List, Optional, Type, TypeVar

from fastapi import HTTPException
from sqlalchemy.orm import Session

from database import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    def __init__(self, db: Session, model: Type[T]) -> None:
        self.db = db
        self.model = model

    def get(self, id: int) -> Optional[T]:
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_or_404(self, id: int, detail: Optional[str] = None) -> T:
        entity = self.get(id)
        if entity is None:
            raise HTTPException(
                status_code=404,
                detail=detail or f"{self.model.__name__} {id} introuvable",
            )
        return entity

    def list(self, skip: int = 0, limit: int = 100, **filters: Any) -> List[T]:
        query = self.db.query(self.model)
        for attr, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, attr) == value)
        return query.offset(skip).limit(limit).all()

    def count(self, **filters: Any) -> int:
        query = self.db.query(self.model)
        for attr, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, attr) == value)
        return query.count()

    def create(self, schema_in: Any) -> T:
        data = schema_in if isinstance(schema_in, dict) else schema_in.model_dump(exclude_unset=False)
        entity = self.model(**data)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def update(self, entity: T, schema_in: Any) -> T:
        data = schema_in if isinstance(schema_in, dict) else schema_in.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(entity, field, value)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity: T) -> None:
        self.db.delete(entity)
        self.db.commit()
