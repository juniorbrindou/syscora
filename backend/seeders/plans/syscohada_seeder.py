from __future__ import annotations

from pathlib import Path

import models
from seeders.plans.chart_yaml_seeder import YamlChartSeeder


class SyscohadaSeeder(YamlChartSeeder):
    plan = models.PlanComptable.SYSCOHADA
    seed_version = 1
    metadata_path = Path(__file__).parent / "syscohada" / "metadata.yaml"
    comptes_path = Path(__file__).parent / "syscohada" / "comptes.yaml"

