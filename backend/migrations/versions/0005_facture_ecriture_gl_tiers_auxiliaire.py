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
    op.add_column(
        "factures",
        sa.Column("ecriture_gl_id", sa.Integer(), sa.ForeignKey("ecritures_grand_livre.id"), nullable=True),
    )
    op.add_column(
        "tiers",
        sa.Column("compte_auxiliaire_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tiers", "compte_auxiliaire_id")
    op.drop_column("factures", "ecriture_gl_id")
