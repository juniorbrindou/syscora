from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

import models
from plan_compte_service import PLAN_ROLE_TO_SYSTEM_ROLE, ensure_plan_compte_config_from_roles
from seeders.base import ChartSeeder
from seeders.registry import upsert_registry
from seeders.utils import read_yaml


class YamlChartSeeder(ChartSeeder):
    metadata_path: Path
    comptes_path: Path

    def run(self, db: Session, dry_run: bool = False) -> dict:
        metadata = read_yaml(self.metadata_path)
        comptes = read_yaml(self.comptes_path)
        registry = upsert_registry(db, metadata, seed_version=self.seed_version)

        classes_by_num = {}
        for cls in metadata["classes"]:
            row = db.query(models.ClasseComptable).filter(
                models.ClasseComptable.chart_of_accounts == self.plan.value,
                models.ClasseComptable.numero == int(cls["numero"]),
            ).first()
            if not row:
                row = models.ClasseComptable(
                    numero=int(cls["numero"]),
                    libelle=cls["libelle"],
                    chart_of_accounts=self.plan.value,
                )
                db.add(row)
                db.flush()
            else:
                row.libelle = cls["libelle"]
            classes_by_num[int(cls["numero"])] = row

        comptes_by_num = {
            c.numero: c
            for c in db.query(models.CompteGeneral).filter(
                models.CompteGeneral.chart_of_accounts == self.plan.value
            ).all()
        }

        created = 0
        updated = 0
        for item in comptes:
            classe = classes_by_num[int(item["classe"])]
            row = comptes_by_num.get(item["numero"])
            if not row:
                row = models.CompteGeneral(
                    numero=item["numero"],
                    chart_of_accounts=self.plan.value,
                    classe_id=classe.id,
                    created_at=models._now(),
                    type=models.TypeCompteGeneral(item["type"]),
                    libelle=item["libelle"],
                )
                db.add(row)
                db.flush()
                created += 1
            else:
                updated += 1

            row.libelle = item["libelle"]
            row.type = models.TypeCompteGeneral(item["type"])
            row.classe_id = classe.id
            row.niveau = int(item.get("niveau", 3))
            row.is_collectif = bool(item.get("is_collectif", False))
            row.allow_manual_entry = bool(item.get("allow_manual_entry", True))
            row.system_role = (
                models.SystemAccountRole(item["system_role"])
                if item.get("system_role")
                else None
            )

        db.flush()

        for item in comptes:
            parent_num = item.get("parent_numero")
            if not parent_num:
                continue
            row = db.query(models.CompteGeneral).filter(
                models.CompteGeneral.chart_of_accounts == self.plan.value,
                models.CompteGeneral.numero == item["numero"],
            ).first()
            parent = db.query(models.CompteGeneral).filter(
                models.CompteGeneral.chart_of_accounts == self.plan.value,
                models.CompteGeneral.numero == parent_num,
            ).first()
            if row:
                row.parent_id = parent.id if parent else None

        db.flush()

        for role, system_role in PLAN_ROLE_TO_SYSTEM_ROLE.items():
            compte = db.query(models.CompteGeneral).filter(
                models.CompteGeneral.chart_of_accounts == self.plan.value,
                models.CompteGeneral.system_role == system_role,
            ).first()
            if not compte:
                continue
            cfg = db.query(models.PlanCompteConfig).filter(
                models.PlanCompteConfig.chart_registry_id == registry.id,
                models.PlanCompteConfig.role == role,
            ).first()
            if not cfg:
                db.add(
                    models.PlanCompteConfig(
                        chart_registry_id=registry.id,
                        role=role,
                        compte_general_id=compte.id,
                    )
                )
            else:
                cfg.compte_general_id = compte.id

        db.flush()
        ensure_plan_compte_config_from_roles(db, self.plan)

        if dry_run:
            db.rollback()
        return {
            "plan": self.plan.value,
            "created": created,
            "updated": updated,
            "seed_version": self.seed_version,
            "dry_run": dry_run,
        }

