from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from models import Facture
from repositories.base import BaseRepository


class FactureRepository(BaseRepository[Facture]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Facture)

    def get_by_numero(self, numero: str, tenant_id: Optional[int] = None) -> Optional[Facture]:
        query = self.db.query(Facture).filter(Facture.numero == numero)
        if tenant_id is not None:
            query = query.filter(Facture.user_id == tenant_id)
        return query.first()

    def list_by_statut(
        self,
        statut: str,
        tenant_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Facture]:
        query = self.db.query(Facture).filter(Facture.statut == statut)
        if tenant_id is not None:
            query = query.filter(Facture.user_id == tenant_id)
        return query.offset(skip).limit(limit).all()

    def list_overdue(self, tenant_id: Optional[int] = None) -> List[Facture]:
        now = datetime.now(timezone.utc)
        query = (
            self.db.query(Facture)
            .filter(Facture.date_echeance < now)
            .filter(Facture.statut != "PAYEE")
        )
        if tenant_id is not None:
            query = query.filter(Facture.user_id == tenant_id)
        return query.all()
