"""TICKET-158 — table articles (catalogue produits/services)

Revision ID: 0013_articles
Revises: 0012_exercice_avoir_relance
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_articles"
down_revision = "0012_exercice_avoir_relance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(30), unique=True, nullable=False),
        sa.Column("designation", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "type",
            sa.Enum("PRODUIT", "SERVICE", name="typearticle"),
            nullable=False,
            server_default="SERVICE",
        ),
        sa.Column("prix_unitaire_ht", sa.Numeric(15, 4), nullable=False),
        sa.Column("taux_tva_id", sa.Integer(), sa.ForeignKey("taux_tva.id"), nullable=False),
        sa.Column("compte_produit_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_articles_id", "articles", ["id"])
    op.create_index("ix_articles_code", "articles", ["code"])


def downgrade() -> None:
    op.drop_index("ix_articles_code", table_name="articles")
    op.drop_index("ix_articles_id", table_name="articles")
    op.drop_table("articles")
    sa.Enum(name="typearticle").drop(op.get_bind(), checkfirst=True)
