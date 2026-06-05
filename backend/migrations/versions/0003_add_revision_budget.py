"""TICKET-004 — tables revisions_budget et lignes_revision_budget

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "revisions_budget" not in tables:
        op.create_table(
            "revisions_budget",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("budget_id", sa.Integer(), sa.ForeignKey("budgets.id"), nullable=False),
            sa.Column("numero", sa.String(50), nullable=False),
            sa.Column("libelle", sa.String(200), nullable=False),
            sa.Column("commentaire", sa.Text(), nullable=True),
            sa.Column("statut", sa.String(20), nullable=False, server_default="BROUILLON"),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("budget_id", "numero", name="uq_revision_budget_numero"),
        )
        op.create_index("ix_revisions_budget_id", "revisions_budget", ["id"])

    if "lignes_revision_budget" not in tables:
        op.create_table(
            "lignes_revision_budget",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("revision_id", sa.Integer(), sa.ForeignKey("revisions_budget.id"), nullable=False),
            sa.Column("ligne_budget_id", sa.Integer(), sa.ForeignKey("lignes_budget.id"), nullable=True),
            sa.Column("compte_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=False),
            sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=True),
            sa.Column("montant_avant", sa.Numeric(15, 2), nullable=False),
            sa.Column("montant_apres", sa.Numeric(15, 2), nullable=False),
            sa.Column("action", sa.String(20), nullable=False),
        )
        op.create_index("ix_lignes_revision_budget_id", "lignes_revision_budget", ["id"])


def downgrade() -> None:
    op.drop_index("ix_lignes_revision_budget_id", table_name="lignes_revision_budget")
    op.drop_table("lignes_revision_budget")
    op.drop_index("ix_revisions_budget_id", table_name="revisions_budget")
    op.drop_table("revisions_budget")
