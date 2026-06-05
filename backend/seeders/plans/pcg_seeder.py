from __future__ import annotations

from pathlib import Path

import models
from seeders.plans.chart_yaml_seeder import YamlChartSeeder


class PCGSeeder(YamlChartSeeder):
    plan = models.PlanComptable.PCG
    seed_version = 1
    metadata_path = Path(__file__).parent / "pcg" / "metadata.yaml"
    comptes_path = Path(__file__).parent / "pcg" / "comptes.yaml"

