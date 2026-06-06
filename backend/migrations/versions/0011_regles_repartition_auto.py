"""TICKET-104 — tables règles et exécutions répartition automatique

Revision ID: 0011_regles_repartition_auto
Revises: 0010_add_export_action_audit
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_regles_repartition_auto"
down_revision = "0010_add_export_action_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "regles_repartition",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column(
            "type_cle",
            sa.Enum("FIXE", "PROPORTIONNEL_SECTION", name="typeclerepartition"),
            nullable=False,
        ),
        sa.Column("axe_cible_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=True),
        sa.Column("compte_prefix", sa.String(20), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_regles_repartition_id", "regles_repartition", ["id"])

    op.create_table(
        "regles_repartition_lignes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("regle_id", sa.Integer(), sa.ForeignKey("regles_repartition.id"), nullable=False),
        sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=False),
        sa.Column("section_id", sa.Integer(), sa.ForeignKey("sections_analytiques.id"), nullable=True),
        sa.Column("pourcentage", sa.Numeric(5, 2), nullable=True),
        sa.Column("poids", sa.Numeric(10, 2), nullable=True),
    )

    op.create_table(
        "executions_repartition",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("regle_id", sa.Integer(), sa.ForeignKey("regles_repartition.id"), nullable=False),
        sa.Column(
            "mode",
            sa.Enum("SIMULATION", "EXECUTION", name="modeexecutionrepartition"),
            nullable=False,
        ),
        sa.Column("date_debut", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("nb_cibles", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("nb_traitees", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("nb_ignorees", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("montant_total", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("executed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("warnings", sa.Text(), nullable=True),
    )

    op.create_table(
        "execution_repartition_lignes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("execution_id", sa.Integer(), sa.ForeignKey("executions_repartition.id"), nullable=False),
        sa.Column("ecriture_source_id", sa.Integer(), sa.ForeignKey("ecritures_analytiques.id"), nullable=False),
        sa.Column("repartition_id", sa.Integer(), sa.ForeignKey("repartitions_analytiques.id"), nullable=True),
        sa.Column("montant_source", sa.Numeric(15, 2), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("execution_repartition_lignes")
    op.drop_table("executions_repartition")
    op.drop_table("regles_repartition_lignes")
    op.drop_table("regles_repartition")
    op.execute("DROP TYPE IF EXISTS modeexecutionrepartition")
    op.execute("DROP TYPE IF EXISTS typeclerepartition")
