#!/usr/bin/env python3
"""CLI admin Syscora : gestion des tenants depuis la console."""
from __future__ import annotations

import argparse
import os
import re
import secrets
import sys
from datetime import datetime

# Assure que le répertoire backend est dans le PATH
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()


def _get_master_db():
    from master_database import MasterSessionLocal, init_master_db
    init_master_db()
    return MasterSessionLocal()


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _log_operation(master_db, operation: str, tenant_slug: str | None, details: str | None = None):
    from master_models import AdminOperationLog
    master_db.add(AdminOperationLog(
        operation=operation,
        tenant_slug=tenant_slug,
        performed_by="cli",
        details=details,
    ))
    master_db.commit()


# ── Commandes tenant ──────────────────────────────────────────────────────────

def cmd_tenant_create(args):
    from tenant_registry import tenant_registry

    slug = args.slug or _slugify(args.name)
    password = args.admin_password or secrets.token_urlsafe(16)

    print(f"Création du tenant '{slug}' (plan={args.plan}, admin={args.admin_email})…")
    master_db = _get_master_db()
    try:
        tenant = tenant_registry.create_tenant(
            master_db,
            name=args.name,
            slug=slug,
            plan=args.plan,
            admin_email=args.admin_email,
            admin_password=password,
            demo_data=args.demo_data,
        )
        _log_operation(master_db, "create_tenant", slug, f"admin={args.admin_email}")
        print(f"[OK] Tenant '{tenant.slug}' créé avec succès")
        print(f"  Admin    : {args.admin_email}")
        print(f"  Password : {password}  ← CONSERVEZ CE MOT DE PASSE")
        print(f"  Plan     : {tenant.plan.value}")
        print(f"  DB URL   : {tenant.db_url}")
        print(f"  Fichiers : {tenant.files_path}")
    finally:
        master_db.close()


def cmd_tenant_list(args):
    import master_models as mm
    master_db = _get_master_db()
    try:
        tenants = master_db.query(mm.Tenant).order_by(mm.Tenant.created_at).all()
        if not tenants:
            print("Aucun tenant enregistré.")
            return
        header = f"{'SLUG':<25} {'NOM':<30} {'PLAN':<12} {'STATUT':<12} {'CRÉÉ LE'}"
        print(header)
        print("-" * len(header))
        for t in tenants:
            created = t.created_at.strftime("%Y-%m-%d") if t.created_at else "?"
            print(f"{t.slug:<25} {t.name:<30} {t.plan.value:<12} {t.status.value:<12} {created}")
    finally:
        master_db.close()


def cmd_tenant_info(args):
    import master_models as mm
    master_db = _get_master_db()
    try:
        tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == args.slug).first()
        if not tenant:
            print(f"Tenant '{args.slug}' introuvable.")
            sys.exit(1)
        db_display = re.sub(r":[^:@]+@", ":***@", tenant.db_url)
        print(f"Slug      : {tenant.slug}")
        print(f"Nom       : {tenant.name}")
        print(f"Plan      : {tenant.plan.value}")
        print(f"Statut    : {tenant.status.value}")
        print(f"DB URL    : {db_display}")
        print(f"Fichiers  : {tenant.files_path}")
        print(f"Créé le   : {tenant.created_at}")
        if tenant.expires_at:
            print(f"Expire le : {tenant.expires_at}")
    finally:
        master_db.close()


def cmd_tenant_suspend(args):
    import master_models as mm
    from tenant_registry import tenant_registry

    answer = input(f"Suspendre le tenant '{args.slug}' ? [o/N] ")
    if answer.lower() not in ("o", "oui", "y", "yes"):
        print("Annulé.")
        return

    master_db = _get_master_db()
    try:
        tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == args.slug).first()
        if not tenant:
            print(f"Tenant '{args.slug}' introuvable.")
            sys.exit(1)
        tenant.status = mm.TenantStatus.SUSPENDED
        master_db.commit()
        tenant_registry.invalidate(args.slug)
        _log_operation(master_db, "suspend_tenant", args.slug)
        print(f"✓ Tenant '{args.slug}' suspendu.")
    finally:
        master_db.close()


def cmd_tenant_activate(args):
    import master_models as mm
    master_db = _get_master_db()
    try:
        tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == args.slug).first()
        if not tenant:
            print(f"Tenant '{args.slug}' introuvable.")
            sys.exit(1)
        if tenant.status == mm.TenantStatus.ARCHIVED:
            print("Impossible de réactiver un tenant archivé.")
            sys.exit(1)
        tenant.status = mm.TenantStatus.ACTIVE
        master_db.commit()
        _log_operation(master_db, "activate_tenant", args.slug)
        print(f"✓ Tenant '{args.slug}' activé.")
    finally:
        master_db.close()


# ── Commande superadmin ───────────────────────────────────────────────────────

def cmd_superadmin_create(args):
    from master_models import SuperAdmin
    from auth import hash_password

    password = args.password or secrets.token_urlsafe(16)
    master_db = _get_master_db()
    try:
        existing = master_db.query(SuperAdmin).filter(SuperAdmin.email == args.email).first()
        if existing:
            print(f"Super-admin '{args.email}' existe déjà.")
            return
        master_db.add(SuperAdmin(email=args.email, hashed_password=hash_password(password)))
        master_db.commit()
        _log_operation(master_db, "create_superadmin", None, f"email={args.email}")
        print(f"✓ Super-admin créé : {args.email}")
        if not args.password:
            print(f"  Password : {password}  ← CONSERVEZ CE MOT DE PASSE")
    finally:
        master_db.close()


# ── Commande migrate ──────────────────────────────────────────────────────────

def cmd_migrate(args):
    from tenant_db_init import init_tenant_schema
    import master_models as mm

    master_db = _get_master_db()
    try:
        if args.slug:
            tenant = master_db.query(mm.Tenant).filter(mm.Tenant.slug == args.slug).first()
            if not tenant:
                print(f"Tenant '{args.slug}' introuvable.")
                sys.exit(1)
            tenants = [tenant]
        else:
            tenants = master_db.query(mm.Tenant).filter(
                mm.Tenant.status != mm.TenantStatus.ARCHIVED
            ).all()

        ok, failed = 0, 0
        for t in tenants:
            try:
                init_tenant_schema(t.db_url)
                print(f"✓ {t.slug}")
                ok += 1
            except Exception as exc:
                print(f"✗ {t.slug} : {exc}")
                failed += 1

        print(f"\n{ok} tenant(s) migrés, {failed} en erreur.")
    finally:
        master_db.close()


# ── Commande backup ───────────────────────────────────────────────────────────

def _run_pg_dump(db_url: str, output_path: str) -> bool:
    """Exécute pg_dump vers output_path. Retourne True si succès."""
    import subprocess
    import urllib.parse

    parsed = urllib.parse.urlparse(db_url)
    env = os.environ.copy()
    if parsed.password:
        env["PGPASSWORD"] = parsed.password

    cmd = [
        "pg_dump",
        "--no-password",
        "--format=custom",
        "--compress=6",
        f"--host={parsed.hostname or 'localhost'}",
        f"--port={parsed.port or 5432}",
        f"--username={parsed.username}",
        f"--dbname={parsed.path.lstrip('/')}",
        f"--file={output_path}",
    ]

    result = subprocess.run(cmd, env=env, capture_output=True)
    if result.returncode != 0:
        print(f"  pg_dump erreur: {result.stderr.decode().strip()}")
        return False
    return True


def cmd_backup(args):
    from master_database import MasterSessionLocal, init_master_db
    from master_models import Tenant, TenantStatus
    from tenant_file_service import tenant_file_service

    init_master_db()
    master_db = MasterSessionLocal()

    try:
        q = master_db.query(Tenant).filter(Tenant.status != TenantStatus.ARCHIVED)
        if hasattr(args, "slug") and args.slug:
            q = q.filter(Tenant.slug == args.slug)

        tenants = q.all()
        if not tenants:
            print("Aucun tenant trouvé.")
            return

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        ok = failed = 0

        for tenant in tenants:
            backup_dir = tenant_file_service.get_backups_dir(tenant.slug)
            backup_dir.mkdir(parents=True, exist_ok=True)
            out = str(backup_dir / f"{tenant.slug}_{ts}.pgdump")

            print(f"  Backup {tenant.slug} → {out} ...", end=" ", flush=True)
            success = _run_pg_dump(tenant.db_url, out)
            if success:
                print("OK")
                ok += 1
            else:
                print("ERREUR")
                failed += 1

        print(f"\n{ok} backup(s) réussis, {failed} en erreur.")
    finally:
        master_db.close()


# ── Point d'entrée CLI ────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(prog="cli_admin", description="Syscora — Admin CLI")
    sub = parser.add_subparsers(dest="command")

    # tenant create
    p_create = sub.add_parser("tenant-create", help="Créer un nouveau tenant")
    p_create.add_argument("--name", required=True, help="Nom de la société")
    p_create.add_argument("--slug", help="Slug unique (auto-généré si absent)")
    p_create.add_argument("--plan", default="SYSCOHADA", choices=["PCG", "SYSCOHADA"])
    p_create.add_argument("--admin-email", required=True)
    p_create.add_argument("--admin-password", help="Mot de passe admin (généré si absent)")
    p_create.add_argument("--demo-data", action="store_true", help="Inclure des données de démo")
    p_create.set_defaults(func=cmd_tenant_create)

    # tenant list
    p_list = sub.add_parser("tenant-list", help="Lister les tenants")
    p_list.set_defaults(func=cmd_tenant_list)

    # tenant info
    p_info = sub.add_parser("tenant-info", help="Détails d'un tenant")
    p_info.add_argument("--slug", required=True)
    p_info.set_defaults(func=cmd_tenant_info)

    # tenant suspend
    p_suspend = sub.add_parser("tenant-suspend", help="Suspendre un tenant")
    p_suspend.add_argument("--slug", required=True)
    p_suspend.set_defaults(func=cmd_tenant_suspend)

    # tenant activate
    p_activate = sub.add_parser("tenant-activate", help="Activer un tenant")
    p_activate.add_argument("--slug", required=True)
    p_activate.set_defaults(func=cmd_tenant_activate)

    # superadmin create
    p_sa = sub.add_parser("superadmin-create", help="Créer un super-admin")
    p_sa.add_argument("--email", required=True)
    p_sa.add_argument("--password", help="Mot de passe (généré si absent)")
    p_sa.set_defaults(func=cmd_superadmin_create)

    # migrate
    p_migrate = sub.add_parser("migrate", help="Appliquer les migrations DB tenant(s)")
    p_migrate.add_argument("--slug", help="Migrer un seul tenant (tous si absent)")
    p_migrate.set_defaults(func=cmd_migrate)

    # backup
    p_backup = sub.add_parser("backup", help="Backup d'un ou tous les tenants")
    p_backup.add_argument("--slug", help="Tenant ciblé (tous si absent)")
    p_backup.set_defaults(func=cmd_backup)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
