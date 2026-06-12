"""TICKET-164 — champs légaux Factur-X sur tiers (tva_intracom, code_pays)

Revision ID: 0017_facturx_champs_legaux
Revises: 0016_pieces_jointes
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_facturx_champs_legaux"
down_revision = "0016_pieces_jointes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tiers", sa.Column("tva_intracom", sa.String(20), nullable=True))
    op.add_column("tiers", sa.Column("code_pays", sa.String(2), nullable=False, server_default="FR"))


def downgrade() -> None:
    op.drop_column("tiers", "code_pays")
    op.drop_column("tiers", "tva_intracom")
