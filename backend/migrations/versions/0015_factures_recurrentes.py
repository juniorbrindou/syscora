"""TICKET-161 — tables factures_recurrentes, lignes_facture_recurrente + lien factures

Revision ID: 0015_factures_recurrentes
Revises: 0014_devis
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_factures_recurrentes"
down_revision = "0014_devis"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "factures_recurrentes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("tiers_id", sa.Integer(), sa.ForeignKey("tiers.id"), nullable=False),
        sa.Column(
            "periodicite",
            sa.Enum("MENSUELLE", "TRIMESTRIELLE", "SEMESTRIELLE", "ANNUELLE", name="periodiciterecurrence"),
            nullable=False,
        ),
        sa.Column("jour_emission", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("date_debut", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("prochaine_emission", sa.DateTime(timezone=True), nullable=False),
        sa.Column("echeance_jours", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("nb_factures_generees", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_factures_recurrentes_id", "factures_recurrentes", ["id"])
    op.create_index("ix_factures_recurrentes_prochaine_emission", "factures_recurrentes", ["prochaine_emission"])

    op.create_table(
        "lignes_facture_recurrente",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("facture_recurrente_id", sa.Integer(), sa.ForeignKey("factures_recurrentes.id"), nullable=False),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id"), nullable=True),
        sa.Column("designation", sa.String(500), nullable=False),
        sa.Column("quantite", sa.Numeric(10, 4), nullable=False),
        sa.Column("prix_unitaire_ht", sa.Numeric(15, 4), nullable=False),
        sa.Column("taux_tva_id", sa.Integer(), sa.ForeignKey("taux_tva.id"), nullable=False),
    )
    op.create_index("ix_lignes_facture_recurrente_id", "lignes_facture_recurrente", ["id"])

    op.add_column(
        "factures",
        sa.Column("facture_recurrente_id", sa.Integer(), sa.ForeignKey("factures_recurrentes.id"), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("factures", "facture_recurrente_id")
    op.drop_index("ix_lignes_facture_recurrente_id", table_name="lignes_facture_recurrente")
    op.drop_table("lignes_facture_recurrente")
    op.drop_index("ix_factures_recurrentes_prochaine_emission", table_name="factures_recurrentes")
    op.drop_index("ix_factures_recurrentes_id", table_name="factures_recurrentes")
    op.drop_table("factures_recurrentes")
    sa.Enum(name="periodiciterecurrence").drop(op.get_bind(), checkfirst=True)
