"""Société : RCCM, compte contribuable, pays, devise ; SIRET / TVA UE facultatifs

Revision ID: 0019_societe_ohada_devise
Revises: 0018_logo_variants
"""
from alembic import op
import sqlalchemy as sa

revision = "0019_societe_ohada_devise"
down_revision = "0018_logo_variants"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("parametres_societe", sa.Column("rccm", sa.String(50), nullable=True))
    op.add_column("parametres_societe", sa.Column("numero_contribuable", sa.String(30), nullable=True))
    op.add_column("parametres_societe", sa.Column("pays", sa.String(2), nullable=True))
    op.add_column("parametres_societe", sa.Column("devise", sa.String(3), nullable=True))
    op.alter_column("parametres_societe", "siret", existing_type=sa.String(14), nullable=True)
    op.alter_column("parametres_societe", "tva_intracom", existing_type=sa.String(20), nullable=True)


def downgrade() -> None:
    op.execute("UPDATE parametres_societe SET siret = '' WHERE siret IS NULL")
    op.execute("UPDATE parametres_societe SET tva_intracom = '' WHERE tva_intracom IS NULL")
    op.alter_column("parametres_societe", "tva_intracom", existing_type=sa.String(20), nullable=False)
    op.alter_column("parametres_societe", "siret", existing_type=sa.String(14), nullable=False)
    op.drop_column("parametres_societe", "devise")
    op.drop_column("parametres_societe", "pays")
    op.drop_column("parametres_societe", "numero_contribuable")
    op.drop_column("parametres_societe", "rccm")
