"""Ajout table singleton des paramètres société.

Revision ID: 0009
Revises: 0008
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009"
down_revision: Union[str, Sequence[str], None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "parametres_societe" not in tables:
        op.create_table(
            "parametres_societe",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("nom", sa.String(length=200), nullable=False),
            sa.Column("adresse", sa.Text(), nullable=False),
            sa.Column("siret", sa.String(length=14), nullable=False),
            sa.Column("tva_intracom", sa.String(length=20), nullable=False),
            sa.Column("logo_url", sa.String(length=500), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_parametres_societe_id", "parametres_societe", ["id"], unique=False)

        op.execute(
            sa.text(
                """
                INSERT INTO parametres_societe (id, nom, adresse, siret, tva_intracom, logo_url)
                VALUES (:id, :nom, :adresse, :siret, :tva_intracom, :logo_url)
                """
            ).bindparams(
                id=1,
                nom="Syscora Demo SAS",
                adresse="12 rue de la Comptabilité\n75001 Paris",
                siret="12345678900012",
                tva_intracom="FR12345678901",
                logo_url=None,
            )
        )


def downgrade() -> None:
    op.drop_index("ix_parametres_societe_id", table_name="parametres_societe")
    op.drop_table("parametres_societe")
