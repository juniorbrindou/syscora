"""Support multi-plan comptable : PCG et SYSCOHADA

- Crée la table global_settings (stocke le plan actif)
- Ajoute la colonne chart_of_accounts sur classes_comptables et comptes_generaux
- Supprime les contraintes UNIQUE globales sur numero (remplacées par unicité par plan)

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-04
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PLAN_ENUM = sa.Enum("PCG", "SYSCOHADA", name="plancomptable")


def upgrade() -> None:
    # ── Table global_settings ─────────────────────────────────────────────────
    op.create_table(
        "global_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), unique=True, nullable=False),
        sa.Column("value", sa.String(200), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── classes_comptables : ajout chart_of_accounts ──────────────────────────
    PLAN_ENUM.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "classes_comptables",
        sa.Column("chart_of_accounts", sa.String(20), nullable=False, server_default="PCG"),
    )
    # Données existantes = PCG → déjà couvert par server_default

    # Supprime l'ancien index unique global sur numero s'il existe
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    classes_constraints = [c["name"] for c in inspector.get_unique_constraints("classes_comptables") if c.get("name")]
    if "classes_comptables_numero_key" in classes_constraints:
        op.drop_constraint("classes_comptables_numero_key", "classes_comptables", type_="unique")

    # Nouveau : unicité (numero, chart_of_accounts)
    op.create_unique_constraint(
        "uq_classes_numero_plan",
        "classes_comptables",
        ["numero", "chart_of_accounts"],
    )

    # ── comptes_generaux : ajout chart_of_accounts ────────────────────────────
    op.add_column(
        "comptes_generaux",
        sa.Column("chart_of_accounts", sa.String(20), nullable=False, server_default="PCG"),
    )

    # Supprime l'ancien index unique global sur numero s'il existe
    comptes_constraints = [c["name"] for c in inspector.get_unique_constraints("comptes_generaux") if c.get("name")]
    if "comptes_generaux_numero_key" in comptes_constraints:
        op.drop_constraint("comptes_generaux_numero_key", "comptes_generaux", type_="unique")

    # Supprime l'ancien index sur numero (sera recréé comme index partiel)
    op.drop_index("ix_comptes_generaux_numero", table_name="comptes_generaux")
    # Nouveau : unicité (numero, chart_of_accounts)
    op.create_unique_constraint(
        "uq_comptes_numero_plan",
        "comptes_generaux",
        ["numero", "chart_of_accounts"],
    )
    op.create_index("ix_comptes_generaux_numero", "comptes_generaux", ["numero"])


def downgrade() -> None:
    # Restaure l'état d'avant
    op.drop_index("ix_comptes_generaux_numero", table_name="comptes_generaux")
    op.drop_constraint("uq_comptes_numero_plan", "comptes_generaux", type_="unique")
    op.drop_column("comptes_generaux", "chart_of_accounts")
    op.create_unique_constraint("comptes_generaux_numero_key", "comptes_generaux", ["numero"])
    op.create_index("ix_comptes_generaux_numero", "comptes_generaux", ["numero"])

    op.drop_constraint("uq_classes_numero_plan", "classes_comptables", type_="unique")
    op.drop_column("classes_comptables", "chart_of_accounts")
    op.create_unique_constraint("classes_comptables_numero_key", "classes_comptables", ["numero"])

    op.drop_table("global_settings")
    PLAN_ENUM.drop(op.get_bind(), checkfirst=True)
