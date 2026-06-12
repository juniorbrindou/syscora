"""TICKET-159 — tables devis et lignes_devis

Revision ID: 0014_devis
Revises: 0013_articles
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_devis"
down_revision = "0013_articles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "devis",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("numero", sa.String(30), unique=True, nullable=False),
        sa.Column(
            "statut",
            sa.Enum("BROUILLON", "ENVOYE", "ACCEPTE", "REFUSE", "EXPIRE", "CONVERTI", name="devisstatut"),
            nullable=False,
            server_default="BROUILLON",
        ),
        sa.Column("tiers_id", sa.Integer(), sa.ForeignKey("tiers.id"), nullable=False),
        sa.Column("date_devis", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_validite", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("total_ht", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("total_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("total_ttc", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("facture_id", sa.Integer(), sa.ForeignKey("factures.id"), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_devis_id", "devis", ["id"])
    op.create_index("ix_devis_numero", "devis", ["numero"])

    op.create_table(
        "lignes_devis",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("devis_id", sa.Integer(), sa.ForeignKey("devis.id"), nullable=False),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id"), nullable=True),
        sa.Column("designation", sa.String(500), nullable=False),
        sa.Column("quantite", sa.Numeric(10, 4), nullable=False),
        sa.Column("prix_unitaire_ht", sa.Numeric(15, 4), nullable=False),
        sa.Column("montant_ht", sa.Numeric(15, 2), nullable=False),
        sa.Column("montant_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("montant_ttc", sa.Numeric(15, 2), nullable=False),
        sa.Column("taux_tva_id", sa.Integer(), sa.ForeignKey("taux_tva.id"), nullable=False),
    )
    op.create_index("ix_lignes_devis_id", "lignes_devis", ["id"])


def downgrade() -> None:
    op.drop_index("ix_lignes_devis_id", table_name="lignes_devis")
    op.drop_table("lignes_devis")
    op.drop_index("ix_devis_numero", table_name="devis")
    op.drop_index("ix_devis_id", table_name="devis")
    op.drop_table("devis")
    sa.Enum(name="devisstatut").drop(op.get_bind(), checkfirst=True)
