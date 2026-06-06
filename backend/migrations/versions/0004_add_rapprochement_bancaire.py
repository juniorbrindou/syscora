"""TICKET-006 — table pivot rapprochements_bancaires

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "rapprochements_bancaires" not in tables:
        op.create_table(
            "rapprochements_bancaires",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("transaction_id", sa.Integer(), sa.ForeignKey("transactions_bancaires.id"), nullable=False),
            sa.Column("ligne_ecriture_id", sa.Integer(), sa.ForeignKey("lignes_ecriture.id"), nullable=False),
            sa.Column("score", sa.Float(), nullable=True),
            sa.Column("mode", sa.Enum("AUTO", "MANUEL", name="moderapprochement"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("transaction_id", name="uq_rapprochement_transaction"),
            sa.UniqueConstraint("ligne_ecriture_id", name="uq_rapprochement_ligne"),
        )
        op.create_index("ix_rapprochements_bancaires_id", "rapprochements_bancaires", ["id"])


def downgrade() -> None:
    op.drop_index("ix_rapprochements_bancaires_id", table_name="rapprochements_bancaires")
    op.drop_table("rapprochements_bancaires")
    op.execute("DROP TYPE IF EXISTS moderapprochement")
