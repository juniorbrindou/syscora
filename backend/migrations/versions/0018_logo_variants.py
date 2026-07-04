"""Variantes logo — logo_icon_url (court) + favicon_url sur parametres_societe

Revision ID: 0018_logo_variants
Revises: 0017_facturx_champs_legaux
"""
from alembic import op
import sqlalchemy as sa

revision = "0018_logo_variants"
down_revision = "0017_facturx_champs_legaux"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("parametres_societe", sa.Column("logo_icon_url", sa.String(500), nullable=True))
    op.add_column("parametres_societe", sa.Column("favicon_url", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("parametres_societe", "favicon_url")
    op.drop_column("parametres_societe", "logo_icon_url")
