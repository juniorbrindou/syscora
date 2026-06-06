from __future__ import annotations

import os

from sqlalchemy.orm import Session

import models
from seeders.plans import PCGSeeder, SyscohadaSeeder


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


def _seed_tva(db: Session) -> None:
    defaults = [
        (0.0, "Exonéré / Hors TVA"),
        (5.5, "TVA 5.5% — Taux réduit"),
        (10.0, "TVA 10% — Taux intermédiaire"),
        (20.0, "TVA 20% — Taux normal"),
    ]
    existing = {(float(t.taux), t.libelle) for t in db.query(models.TauxTVA).all()}
    for taux, libelle in defaults:
        if (taux, libelle) not in existing:
            db.add(models.TauxTVA(taux=taux, libelle=libelle))
    db.flush()


def _seed_demo_data(db: Session, admin_id: int) -> None:
    """Données de démonstration (comptes analytiques + écritures). Optionnel."""
    if db.query(models.EcritureAnalytique).first():
        return
    comptes_data = [
        ("601000", "Achats de marchandises", models.TypeCompte.CHARGE),
        ("621000", "Personnel extérieur", models.TypeCompte.CHARGE),
        ("626000", "Frais postaux et télécom", models.TypeCompte.CHARGE),
        ("641000", "Rémunérations du personnel", models.TypeCompte.CHARGE),
        ("701000", "Ventes de produits finis", models.TypeCompte.PRODUIT),
        ("706000", "Prestations de services", models.TypeCompte.PRODUIT),
    ]
    comptes = []
    for code, libelle, typ in comptes_data:
        c = models.CompteAnalytique(code=code, libelle=libelle, type=typ)
        db.add(c)
        comptes.append(c)
    db.flush()

    axes_data = [
        ("CC-IT", "Centre IT & Infra", models.TypeAxe.CENTRE_COUT),
        ("CC-MKT", "Marketing & Com", models.TypeAxe.CENTRE_COUT),
        ("CC-RH", "Ressources Humaines", models.TypeAxe.CENTRE_COUT),
        ("PRJ-ALPHA", "Projet Alpha", models.TypeAxe.PROJET),
        ("PRJ-BETA", "Projet Beta", models.TypeAxe.PROJET),
        ("DEPT-FINANCE", "Direction Financière", models.TypeAxe.DEPARTEMENT),
    ]
    axes = []
    for code, libelle, typ in axes_data:
        a = models.AxeAnalytique(code=code, libelle=libelle, type=typ)
        db.add(a)
        axes.append(a)
    db.flush()

    from datetime import datetime, timezone
    demo_ecritures = [
        (datetime(2026, 1, 15, tzinfo=timezone.utc), "Achat matériel IT", 12500.00, models.SensEcriture.DEBIT, comptes[0], axes[0]),
        (datetime(2026, 2, 3, tzinfo=timezone.utc), "Campagne LinkedIn", 3200.00, models.SensEcriture.DEBIT, comptes[1], axes[1]),
        (datetime(2026, 2, 28, tzinfo=timezone.utc), "Salaires Fév 2026", 45000.00, models.SensEcriture.DEBIT, comptes[3], axes[2]),
        (datetime(2026, 3, 10, tzinfo=timezone.utc), "Prestation client A", 28000.00, models.SensEcriture.CREDIT, comptes[5], axes[3]),
        (datetime(2026, 3, 20, tzinfo=timezone.utc), "Frais télécom Mars", 850.00, models.SensEcriture.DEBIT, comptes[2], axes[0]),
        (datetime(2026, 4, 5, tzinfo=timezone.utc), "Vente produit B", 15000.00, models.SensEcriture.CREDIT, comptes[4], axes[4]),
        (datetime(2026, 4, 30, tzinfo=timezone.utc), "Salaires Avr 2026", 47000.00, models.SensEcriture.DEBIT, comptes[3], axes[2]),
        (datetime(2026, 5, 2, tzinfo=timezone.utc), "Mission conseil externe", 6500.00, models.SensEcriture.DEBIT, comptes[1], axes[5]),
        (datetime(2026, 5, 8, tzinfo=timezone.utc), "Prestation client B", 32000.00, models.SensEcriture.CREDIT, comptes[5], axes[3]),
    ]
    for i, (date, libelle, montant, sens, compte, axe) in enumerate(demo_ecritures, start=1):
        db.add(models.EcritureAnalytique(
            reference=f"ECR-{date.strftime('%Y%m%d')}-{i:05d}",
            date_ecriture=date,
            libelle=libelle,
            montant=montant,
            sens=sens,
            devise="EUR",
            compte_id=compte.id,
            axe_id=axe.id,
            user_id=admin_id,
        ))
    db.flush()


def _seed_repartition_rules(db: Session) -> None:
    """Règles demo Epic 4 — frais généraux 70/30 IT/MKT."""
    if db.query(models.RegleRepartition).first():
        return
    axes = {a.code: a for a in db.query(models.AxeAnalytique).all()}
    axe_it = axes.get("CC-IT")
    axe_mkt = axes.get("CC-MKT")
    if not axe_it or not axe_mkt:
        return
    regle = models.RegleRepartition(
        libelle="Frais généraux IT/MKT 70-30",
        type_cle=models.TypeCleRepartition.FIXE,
        axe_cible_id=axe_it.id,
        compte_prefix="6",
        is_active=True,
    )
    db.add(regle)
    db.flush()
    db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_it.id, pourcentage=70))
    db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_mkt.id, pourcentage=30))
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
        _seed_tva(db)

        if demo_data:
            _seed_demo_data(db, admin_id)
            _seed_repartition_rules(db)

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

    actual_plan = plan or models.PlanComptable.PCG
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
        _seed_tva(db)

        if os.getenv("SEED_DEMO_DATA", "").lower() in ("1", "true", "yes"):
            admin = db.query(models.User).first()
            if admin:
                _seed_demo_data(db, admin.id)
                _seed_repartition_rules(db)

        if dry_run:
            db.rollback()
        else:
            db.commit()
        return results
    except Exception:
        db.rollback()
        raise
