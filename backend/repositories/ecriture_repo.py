from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import EcritureAnalytique, SensEcriture
from repositories.base import BaseRepository


class EcritureRepository(BaseRepository[EcritureAnalytique]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, EcritureAnalytique)

    def list_by_axe(
        self,
        axe_id: int,
        tenant_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[EcritureAnalytique]:
        query = self.db.query(EcritureAnalytique).filter(
            EcritureAnalytique.axe_id == axe_id
        )
        if tenant_id is not None:
            query = query.filter(EcritureAnalytique.user_id == tenant_id)
        return query.offset(skip).limit(limit).all()

    def list_by_compte(
        self,
        compte_id: int,
        tenant_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[EcritureAnalytique]:
        query = self.db.query(EcritureAnalytique).filter(
            EcritureAnalytique.compte_id == compte_id
        )
        if tenant_id is not None:
            query = query.filter(EcritureAnalytique.user_id == tenant_id)
        return query.offset(skip).limit(limit).all()

    def sum_by_periode(
        self,
        tenant_id: Optional[int],
        date_debut: datetime,
        date_fin: datetime,
    ) -> Dict[str, float]:
        query = self.db.query(
            EcritureAnalytique.sens,
            func.coalesce(func.sum(EcritureAnalytique.montant), 0.0).label("total"),
        ).filter(
            EcritureAnalytique.date_ecriture >= date_debut,
            EcritureAnalytique.date_ecriture <= date_fin,
        )
        if tenant_id is not None:
            query = query.filter(EcritureAnalytique.user_id == tenant_id)

        rows = query.group_by(EcritureAnalytique.sens).all()
        result: Dict[str, float] = {SensEcriture.DEBIT: 0.0, SensEcriture.CREDIT: 0.0}
        for sens, total in rows:
            result[sens] = float(total)
        return result
