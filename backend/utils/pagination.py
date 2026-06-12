from fastapi import Query
from sqlalchemy.orm import Query as SAQuery


class PaginationParams:
    def __init__(
        self,
        skip: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=200),
    ) -> None:
        self.skip = skip
        self.limit = limit


def paginate(query: SAQuery, skip: int, limit: int) -> tuple[list, int]:
    """Retourne (items, total) depuis une query SQLAlchemy."""
    total = query.count()
    items = query.offset(skip).limit(limit).all()
    return items, total
