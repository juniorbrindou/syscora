from __future__ import annotations

from pathlib import Path

import yaml


def read_yaml(path: Path) -> dict | list:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}

