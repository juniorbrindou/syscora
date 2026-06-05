from __future__ import annotations

import argparse
import json

import models
from database import SessionLocal
from seeders.orchestrator import seed_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Seeders plans comptables Syscora")
    parser.add_argument("--plan", choices=[p.value for p in models.PlanComptable], default=None)
    parser.add_argument("--dry-run", action="store_true", help="Exécute sans persister")
    parser.add_argument("--force", action="store_true", help="Force la ré-exécution même seed_version identique")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        selected = models.PlanComptable(args.plan) if args.plan else None
        result = seed_all(db, plan=selected, dry_run=args.dry_run, force=args.force)
        print(json.dumps({"ok": True, "dry_run": args.dry_run, "results": result}, ensure_ascii=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()

