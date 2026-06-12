"""TICKET-163 — table pieces_jointes (GED polymorphe)

Revision ID: 0016_pieces_jointes
Revises: 0015_factures_recurrentes
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_pieces_jointes"
down_revision = "0015_factures_recurrentes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pieces_jointes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "entite_type",
            sa.Enum("FACTURE", "ECRITURE_GL", "DEVIS", "AVOIR", name="entitepiecejointe"),
            nullable=False,
        ),
        sa.Column("entite_id", sa.Integer(), nullable=False),
        sa.Column("nom_fichier", sa.String(255), nullable=False),
        sa.Column("nom_stockage", sa.String(64), unique=True, nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("taille_octets", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_pieces_jointes_id", "pieces_jointes", ["id"])
    op.create_index("ix_pieces_jointes_entite", "pieces_jointes", ["entite_type", "entite_id"])


def downgrade() -> None:
    op.drop_index("ix_pieces_jointes_entite", table_name="pieces_jointes")
    op.drop_index("ix_pieces_jointes_id", table_name="pieces_jointes")
    op.drop_table("pieces_jointes")
    sa.Enum(name="entitepiecejointe").drop(op.get_bind(), checkfirst=True)
