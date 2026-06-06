"""TICKET-008 — FK facture.ecriture_gl_id et tiers.compte_auxiliaire_id

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    factures_cols = [c["name"] for c in inspector.get_columns("factures")]
    if "ecriture_gl_id" not in factures_cols:
        op.add_column(
            "factures",
            sa.Column("ecriture_gl_id", sa.Integer(), sa.ForeignKey("ecritures_grand_livre.id"), nullable=True),
        )

    tiers_cols = [c["name"] for c in inspector.get_columns("tiers")]
    if "compte_auxiliaire_id" not in tiers_cols:
        op.add_column(
            "tiers",
            sa.Column("compte_auxiliaire_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=True),
        )


def downgrade() -> None:
    op.drop_column("tiers", "compte_auxiliaire_id")
    op.drop_column("factures", "ecriture_gl_id")
