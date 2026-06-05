"""Ajout registre plans comptables + hiérarchie comptes.

Revision ID: 0007
Revises: 0006
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SYSTEM_ROLE_ENUM = sa.Enum(
    "CLIENT",
    "FOURNISSEUR",
    "BANQUE",
    "CAISSE",
    "TVA_COLLECTEE",
    "TVA_DEDUCTIBLE",
    "CAPITAL",
    "RESULTAT",
    name="systemaccountrole",
)


def upgrade() -> None:
    bind = op.get_bind()
    SYSTEM_ROLE_ENUM.create(bind, checkfirst=True)

    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if "chart_registry" not in tables:
        op.create_table(
            "chart_registry",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("code", sa.String(length=20), nullable=False),
            sa.Column("libelle", sa.String(length=200), nullable=False),
            sa.Column("version", sa.String(length=50), nullable=False),
            sa.Column("locale", sa.String(length=20), nullable=False),
            sa.Column("numero_pattern", sa.String(length=100), nullable=False),
            sa.Column("seed_version", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("code", name="uq_chart_registry_code"),
        )
        op.create_index("ix_chart_registry_id", "chart_registry", ["id"], unique=False)

    comptes_cols = [c["name"] for c in inspector.get_columns("comptes_generaux")]
    
    if "parent_id" not in comptes_cols:
        op.add_column("comptes_generaux", sa.Column("parent_id", sa.Integer(), nullable=True))
    if "niveau" not in comptes_cols:
        op.add_column("comptes_generaux", sa.Column("niveau", sa.Integer(), nullable=False, server_default="3"))
    if "is_collectif" not in comptes_cols:
        op.add_column("comptes_generaux", sa.Column("is_collectif", sa.Boolean(), nullable=False, server_default=sa.false()))
    if "allow_manual_entry" not in comptes_cols:
        op.add_column(
            "comptes_generaux",
            sa.Column("allow_manual_entry", sa.Boolean(), nullable=False, server_default=sa.true()),
        )
    if "system_role" not in comptes_cols:
        op.add_column("comptes_generaux", sa.Column("system_role", SYSTEM_ROLE_ENUM, nullable=True))

    fks = inspector.get_foreign_keys("comptes_generaux")
    fk_names = [fk["name"] for fk in fks if fk.get("name")]
    if "fk_comptes_generaux_parent_id" not in fk_names:
        op.create_foreign_key(
            "fk_comptes_generaux_parent_id",
            "comptes_generaux",
            "comptes_generaux",
            ["parent_id"],
            ["id"],
        )

    op.execute(
        sa.text(
            """
            INSERT INTO chart_registry (code, libelle, version, locale, numero_pattern, seed_version, is_builtin, is_active, created_at, updated_at)
            VALUES
              ('PCG', 'Plan Comptable Général (France)', '2025-01', 'fr-FR', '^\\d{6}$', 0, true, true, NOW(), NOW()),
              ('SYSCOHADA', 'Système Comptable OHADA (Afrique)', '2017-revised', 'fr-OHADA', '^\\d{1,4}$', 0, true, true, NOW(), NOW())
            ON CONFLICT (code) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_constraint("fk_comptes_generaux_parent_id", "comptes_generaux", type_="foreignkey")
    op.drop_column("comptes_generaux", "system_role")
    op.drop_column("comptes_generaux", "allow_manual_entry")
    op.drop_column("comptes_generaux", "is_collectif")
    op.drop_column("comptes_generaux", "niveau")
    op.drop_column("comptes_generaux", "parent_id")

    op.drop_index("ix_chart_registry_id", table_name="chart_registry")
    op.drop_table("chart_registry")
    SYSTEM_ROLE_ENUM.drop(op.get_bind(), checkfirst=True)

