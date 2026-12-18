from __future__ import annotations

import os

from sqlalchemy.orm import Session

import models
from seeders.plans import PCGSeeder, SyscohadaSeeder
from seeders.comprehensive_demo import seed_comprehensive_history


def _seed_global_settings(db: Session, plan: models.PlanComptable) -> None:
    existing = db.query(models.GlobalSetting).filter(models.GlobalSetting.key == "plan_comptable").first()
    if existing:
        return
    db.add(models.GlobalSetting(key="plan_comptable", value=plan.value))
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
        if code not in existing:
            db.add(models.Journal(code=code, libelle=libelle, type=typ))
    db.flush()


_TVA_PAR_PLAN = {
    models.PlanComptable.PCG: [
        (0.0, "Exonéré / Hors TVA"),
        (5.5, "TVA 5.5% — Taux réduit"),
        (10.0, "TVA 10% — Taux intermédiaire"),
        (20.0, "TVA 20% — Taux normal"),
    ],
    # Côte d'Ivoire (UEMOA) : taux normal 18 %, taux réduit 9 %
    models.PlanComptable.SYSCOHADA: [
        (0.0, "Exonéré / Hors TVA"),
        (9.0, "TVA 9% — Taux réduit"),
        (18.0, "TVA 18% — Taux normal"),
    ],
}


def _seed_tva(db: Session, plan: models.PlanComptable = models.PlanComptable.PCG) -> None:
    defaults = _TVA_PAR_PLAN[plan]
    existing = {(float(t.taux), t.libelle) for t in db.query(models.TauxTVA).all()}
    for taux, libelle in defaults:
        if (taux, libelle) not in existing:
            db.add(models.TauxTVA(taux=taux, libelle=libelle))
    db.flush()


def _seed_articles(db: Session, plan: models.PlanComptable = models.PlanComptable.PCG) -> None:
    if db.query(models.Article).first():
        return
    ohada = plan == models.PlanComptable.SYSCOHADA
    normal = 18.0 if ohada else 20.0
    reduit = 9.0 if ohada else 10.0
    tva_n = db.query(models.TauxTVA).filter(models.TauxTVA.taux == normal).first()
    tva_r = db.query(models.TauxTVA).filter(models.TauxTVA.taux == reduit).first()
    if not tva_n:
        return
    # Prix indicatifs : EUR (PCG) ou FCFA (SYSCOHADA)
    prix = ("400000", "350000", "250000", "800000", "55000") if ohada else ("650", "550", "390", "1200", "85")
    defaults = [
        ("SRV-CONSEIL", "Prestation de conseil (journée)", models.TypeArticle.SERVICE, prix[0] + ".0000", tva_n),
        ("SRV-DEV", "Développement logiciel (journée)", models.TypeArticle.SERVICE, prix[1] + ".0000", tva_n),
        ("SRV-MAINT", "Forfait maintenance mensuel", models.TypeArticle.SERVICE, prix[2] + ".0000", tva_n),
        ("PRD-LICENCE", "Licence logicielle annuelle", models.TypeArticle.PRODUIT, prix[3] + ".0000", tva_n),
        ("PRD-FORMATION", "Support de formation", models.TypeArticle.PRODUIT, prix[4] + ".0000", tva_r or tva_n),
    ]
    for code, designation, typ, prix, tva in defaults:
        db.add(models.Article(
            code=code,
            designation=designation,
            type=typ,
            prix_unitaire_ht=prix,
            taux_tva_id=tva.id,
        ))
    db.flush()


def seed_all_for_tenant(
    db: Session,
    *,
    plan: models.PlanComptable,
    admin_email: str,
    admin_password: str,
    demo_data: bool = False,
) -> None:
    """Seed complet d'une DB tenant fraîchement créée."""
    from auth import hash_password
    import os

    admin_full_name = os.getenv("ADMIN_FULL_NAME", "Administrateur Syscora")

    try:
        # Admin tenant
        if not db.query(models.User).first():
            admin = models.User(
                email=admin_email,
                full_name=admin_full_name,
                hashed_password=hash_password(admin_password),
                role=models.RoleEnum.ADMIN,
                is_email_verified=True,
            )
            db.add(admin)
            db.flush()
            admin_id = admin.id
        else:
            admin_id = db.query(models.User).first().id

        _seed_global_settings(db, plan)

        # Plans comptables
        seeders = [PCGSeeder(), SyscohadaSeeder()]
        active_seeders = [s for s in seeders if s.plan == plan]
        for seeder in active_seeders:
            if seeder.should_run(db, force=False):
                seeder.run(db, dry_run=False)

        _seed_journaux(db)
        _seed_tva(db, plan)
        _seed_articles(db, plan)

        if demo_data and plan == models.PlanComptable.PCG:
            # Le jeu de démo est écrit pour le PCG français (comptes 512/706…, banques FR).
            seed_comprehensive_history(db, admin_id)

        db.commit()
    except Exception:
        db.rollback()
        raise


def seed_all(
    db: Session,
    *,
    plan: models.PlanComptable | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> list[dict]:
    """Compatibilité : seed sur la DB courante (mono-tenant / dev)."""
    from admin_seed import ADMIN_EMAIL, ADMIN_FULL_NAME, resolve_admin_initial_password

    actual_plan = plan or models.PlanComptable.SYSCOHADA
    seeders = [PCGSeeder(), SyscohadaSeeder()]
    if plan:
        seeders = [s for s in seeders if s.plan == plan]

    results: list[dict] = []
    try:
        if not db.query(models.User).first():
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

        _seed_global_settings(db, actual_plan)

        for seeder in seeders:
            if not seeder.should_run(db, force=force):
                results.append({"plan": seeder.plan.value, "skipped": True, "seed_version": seeder.seed_version})
                continue
            results.append(seeder.run(db, dry_run=dry_run))

        _seed_journaux(db)
        _seed_tva(db, actual_plan)
        _seed_articles(db, actual_plan)

        if actual_plan == models.PlanComptable.PCG and os.getenv("SEED_DEMO_DATA", "").lower() in ("1", "true", "yes"):
            admin = db.query(models.User).first()
            if admin:
                seed_comprehensive_history(db, admin.id)

        if dry_run:
            db.rollback()
        else:
            db.commit()
        return results
    except Exception:
        db.rollback()
        raise
