#!/usr/bin/env python3
"""Script de migration v2 → v3 : enregistre la DB existante comme Tenant 'default'.

Usage:
    python scripts/migrate_to_multitenant.py
    python scripts/migrate_to_multitenant.py --slug mon-cabinet --dry-run
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()


def run(slug: str = "default", dry_run: bool = False):
    from master_database import init_master_db, MasterSessionLocal
    import master_models as mm
    from tenant_file_service import tenant_file_service

    db_url = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/syscora")
    files_root = os.getenv("TENANTS_FILES_ROOT", "./data/tenants")

    print("=" * 60)
    print("Migration Syscora v2 → v3 (multi-tenant)")
    print("=" * 60)
    print(f"  Tenant slug   : {slug}")
    print(f"  DB existante  : {re.sub(r':[^:@]+@', ':***@', db_url)}")
    print(f"  Files root    : {files_root}")
    print(f"  Mode          : {'DRY-RUN (aucune modification)' if dry_run else 'LIVE'}")
    print()

    if dry_run:
        print("[DRY-RUN] Les opérations suivantes seraient effectuées :")
        print(f"  1. Initialisation de la master DB")
        print(f"  2. Création du tenant '{slug}' dans la master DB")
        print(f"  3. Création du répertoire : {tenant_file_service.get_tenant_root(slug)}")
        print(f"  4. Mapping admin@syscora.com → tenant '{slug}'")
        print("\n[DRY-RUN] Aucune modification effectuée.")
        return

    # 1. Init master DB
    print("1. Initialisation de la master DB…")
    init_master_db()
    print("   ✓ Master DB initialisée")

    master_db = MasterSessionLocal()
    try:
        # 2. Vérifie si le tenant existe déjà
        existing = master_db.query(mm.Tenant).filter(mm.Tenant.slug == slug).first()
        if existing:
            print(f"   ✓ Tenant '{slug}' déjà enregistré — rien à faire.")
            return

        # 3. Crée l'entrée tenant
        print(f"2. Enregistrement du tenant '{slug}'…")
        files_path = str(tenant_file_service.get_tenant_root(slug))
        tenant = mm.Tenant(
            slug=slug,
            name="Société par défaut",
            status=mm.TenantStatus.ACTIVE,
            plan=mm.TenantPlan.PCG,
            db_url=db_url,
            files_path=files_path,
        )
        master_db.add(tenant)
        master_db.commit()
        master_db.refresh(tenant)
        print(f"   ✓ Tenant '{slug}' enregistré")

        # 4. Crée les répertoires fichiers
        print(f"3. Création des répertoires fichiers…")
        tenant_file_service.init_tenant_dirs(slug)
        print(f"   ✓ Répertoires créés : {files_path}")

        # 5. Enregistre l'admin dans UserTenantMap
        from seeders.master_seed import register_user_tenant
        admin_email = os.getenv("ADMIN_EMAIL", "admin@syscora.com")
        register_user_tenant(master_db, admin_email, slug)
        print(f"4. ✓ Mapping {admin_email} → '{slug}' enregistré")

        print()
        print("=" * 60)
        print("✓ Migration terminée avec succès !")
        print(f"  La DB existante est maintenant le tenant '{slug}'.")
        print(f"  Les utilisateurs peuvent se connecter avec :")
        print(f"    email    : {admin_email}")
        print(f"    tenant   : {slug}")
        print("=" * 60)

    except Exception:
        master_db.rollback()
        raise
    finally:
        master_db.close()


def main():
    parser = argparse.ArgumentParser(description="Migration Syscora v2 → v3 (multi-tenant)")
    parser.add_argument("--slug", default="default", help="Slug du tenant créé (défaut: 'default')")
    parser.add_argument("--dry-run", action="store_true", help="Simule sans modifier")
    args = parser.parse_args()
    run(slug=args.slug, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
