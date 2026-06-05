"""Ajout mapping rôles système vers comptes par plan.

Revision ID: 0008
Revises: 0007
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PLAN_ROLE_ENUM = sa.Enum(
    "CLIENT_COLLECTIF",
    "FOURNISSEUR_COLLECTIF",
    "BANQUE",
    "CAISSE",
    "TVA_COLLECTEE",
    "TVA_DEDUCTIBLE",
    "CAPITAL",
    "RESULTAT",
    name="plancompterole",
)


def upgrade() -> None:
    PLAN_ROLE_ENUM.create(op.get_bind(), checkfirst=True)
    
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "plan_compte_config" not in tables:
        op.create_table(
            "plan_compte_config",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("chart_registry_id", sa.Integer(), nullable=False),
            sa.Column("role", PLAN_ROLE_ENUM, nullable=False),
            sa.Column("compte_general_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["chart_registry_id"], ["chart_registry.id"]),
            sa.ForeignKeyConstraint(["compte_general_id"], ["comptes_generaux.id"]),
            sa.UniqueConstraint("chart_registry_id", "role", name="uq_plan_compte_config_role"),
        )
        op.create_index("ix_plan_compte_config_id", "plan_compte_config", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_plan_compte_config_id", table_name="plan_compte_config")
    op.drop_table("plan_compte_config")
    PLAN_ROLE_ENUM.drop(op.get_bind(), checkfirst=True)

