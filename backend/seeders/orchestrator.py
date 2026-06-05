from __future__ import annotations

from sqlalchemy.orm import Session

import models
from seeders.plans import PCGSeeder, SyscohadaSeeder


def _seed_global_settings(db: Session) -> None:
    if not db.query(models.GlobalSetting).filter(models.GlobalSetting.key == "plan_comptable").first():
        db.add(models.GlobalSetting(key="plan_comptable", value=models.PlanComptable.PCG.value))
    db.flush()


def _seed_journaux(db: Session) -> None:
    journaux = [
        ("ACH", "Journal des Achats", models.TypeJournal.ACHATS),
        ("VTE", "Journal des Ventes", models.TypeJournal.VENTES),
        ("BNQ", "Journal de Banque", models.TypeJournal.BANQUE),
        ("CAI", "Journal de Caisse", models.TypeJournal.CAISSE),
        ("OD", "Journal des Opérations Diverses", models.TypeJournal.OPERATIONS_DIVERSES),
    ]
    existing = {j.code for j in db.query(models.Journal).all()}
    for code, libelle, typ in journaux:
        if code in existing:
            continue
        db.add(models.Journal(code=code, libelle=libelle, type=typ))
    db.flush()


def _seed_tva(db: Session) -> None:
    defaults = [
        (0.0, "Exonéré / Hors TVA"),
        (5.5, "TVA 5.5% — Taux réduit"),
        (10.0, "TVA 10% — Taux intermédiaire"),
        (20.0, "TVA 20% — Taux normal"),
    ]
    existing = {(float(t.taux), t.libelle) for t in db.query(models.TauxTVA).all()}
    for taux, libelle in defaults:
        if (taux, libelle) in existing:
            continue
        db.add(models.TauxTVA(taux=taux, libelle=libelle))
    db.flush()


def _seed_admin_user(db: Session) -> None:
    if db.query(models.User).first():
        return
    from admin_seed import ADMIN_EMAIL, ADMIN_FULL_NAME, resolve_admin_initial_password
    from auth import hash_password

    admin = models.User(
        email=ADMIN_EMAIL,
        full_name=ADMIN_FULL_NAME,
        hashed_password=hash_password(resolve_admin_initial_password()),
        role=models.RoleEnum.ADMIN,
        is_email_verified=True,
    )
    db.add(admin)
    db.flush()


def seed_all(
    db: Session,
    *,
    plan: models.PlanComptable | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> list[dict]:
    seeders = [PCGSeeder(), SyscohadaSeeder()]
    if plan:
        seeders = [s for s in seeders if s.plan == plan]

    results: list[dict] = []
    try:
        _seed_admin_user(db)
        _seed_global_settings(db)
        for seeder in seeders:
            if not seeder.should_run(db, force=force):
                results.append(
                    {
                        "plan": seeder.plan.value,
                        "skipped": True,
                        "seed_version": seeder.seed_version,
                    }
                )
                continue
            results.append(seeder.run(db, dry_run=dry_run))
        _seed_journaux(db)
        _seed_tva(db)

        if dry_run:
            db.rollback()
        else:
            db.commit()
        return results
    except Exception:
        db.rollback()
        raise

