from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

import models


class ChartSeeder(ABC):
    plan: models.PlanComptable
    seed_version: int = 1

    def should_run(self, db: Session, force: bool = False) -> bool:
        if force:
            return True
        registry = db.query(models.ChartRegistry).filter(
            models.ChartRegistry.code == self.plan.value
        ).first()
        if not registry:
            return True
        return int(registry.seed_version or 0) < self.seed_version

    @abstractmethod
    def run(self, db: Session, dry_run: bool = False) -> dict:
        raise NotImplementedError

