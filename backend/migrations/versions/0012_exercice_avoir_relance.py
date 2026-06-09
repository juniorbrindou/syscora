"""TICKET-119 — tables exercice_comptable, avoirs, lignes_avoir, relances_clients

Revision ID: 0012_exercice_avoir_relance
Revises: 0011_regles_repartition_auto
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_exercice_avoir_relance"
down_revision = "0011_regles_repartition_auto"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ExerciceComptable
    op.create_table(
        "exercices_comptables",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("annee", sa.Integer(), nullable=False),
        sa.Column("date_debut", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_fin", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "statut",
            sa.Enum("OUVERT", "EN_COURS_CLOTURE", "CLOS", name="exercicestatut"),
            nullable=False,
            server_default="OUVERT",
        ),
        sa.Column("date_cloture", sa.DateTime(timezone=True), nullable=True),
        sa.Column("clos_par_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("resultat_net", sa.Numeric(15, 2), nullable=True),
        sa.Column("ecritures_resultat_generees", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("report_a_nouveau_genere", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("annee", name="uq_exercice_annee"),
    )
    op.create_index("ix_exercices_comptables_id", "exercices_comptables", ["id"])

    # Avoir
    op.create_table(
        "avoirs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("numero_avoir", sa.String(30), unique=True, nullable=False),
        sa.Column("facture_origine_id", sa.Integer(), sa.ForeignKey("factures.id"), nullable=False),
        sa.Column("tiers_id", sa.Integer(), sa.ForeignKey("tiers.id"), nullable=False),
        sa.Column("date_avoir", sa.DateTime(timezone=True), nullable=False),
        sa.Column("motif", sa.Text(), nullable=False),
        sa.Column("montant_ht", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("montant_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("montant_ttc", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column(
            "statut",
            sa.Enum("BROUILLON", "EMIS", "ANNULE", name="avoirstatut"),
            nullable=False,
            server_default="BROUILLON",
        ),
        sa.Column("ecriture_gl_id", sa.Integer(), sa.ForeignKey("ecritures_grand_livre.id"), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_avoirs_id", "avoirs", ["id"])
    op.create_index("ix_avoirs_numero_avoir", "avoirs", ["numero_avoir"])

    # LigneAvoir
    op.create_table(
        "lignes_avoir",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("avoir_id", sa.Integer(), sa.ForeignKey("avoirs.id"), nullable=False),
        sa.Column("designation", sa.String(500), nullable=False),
        sa.Column("quantite", sa.Numeric(10, 4), nullable=False),
        sa.Column("prix_unitaire_ht", sa.Numeric(15, 4), nullable=False),
        sa.Column("montant_ht", sa.Numeric(15, 2), nullable=False),
        sa.Column("montant_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("montant_ttc", sa.Numeric(15, 2), nullable=False),
        sa.Column("taux_tva_id", sa.Integer(), sa.ForeignKey("taux_tva.id"), nullable=True),
    )
    op.create_index("ix_lignes_avoir_id", "lignes_avoir", ["id"])

    # RelanceClient
    op.create_table(
        "relances_clients",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tiers_id", sa.Integer(), sa.ForeignKey("tiers.id"), nullable=False),
        sa.Column("facture_id", sa.Integer(), sa.ForeignKey("factures.id"), nullable=False),
        sa.Column("date_relance", sa.DateTime(timezone=True), nullable=False),
        sa.Column("niveau", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "canal",
            sa.Enum("EMAIL", "MANUEL", name="relancecanal"),
            nullable=False,
            server_default="EMAIL",
        ),
        sa.Column(
            "statut",
            sa.Enum("ENVOYEE", "ECHEC", "IGNOREE", name="relancestatut"),
            nullable=False,
            server_default="ENVOYEE",
        ),
        sa.Column("email_destinataire", sa.String(255), nullable=True),
        sa.Column("objet_email", sa.String(500), nullable=True),
        sa.Column("corps_email", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_relances_clients_id", "relances_clients", ["id"])
    op.create_index("ix_relances_tiers_id", "relances_clients", ["tiers_id"])
    op.create_index("ix_relances_facture_id", "relances_clients", ["facture_id"])


def downgrade() -> None:
    op.drop_table("relances_clients")
    op.drop_index("ix_relances_facture_id", "relances_clients")
    op.drop_index("ix_relances_tiers_id", "relances_clients")
    op.drop_index("ix_relances_clients_id", "relances_clients")

    op.drop_table("lignes_avoir")
    op.drop_index("ix_lignes_avoir_id", "lignes_avoir")

    op.drop_table("avoirs")
    op.drop_index("ix_avoirs_numero_avoir", "avoirs")
    op.drop_index("ix_avoirs_id", "avoirs")

    op.drop_table("exercices_comptables")
    op.drop_index("ix_exercices_comptables_id", "exercices_comptables")

    op.execute("DROP TYPE IF EXISTS exercicestatut")
    op.execute("DROP TYPE IF EXISTS avoirstatut")
    op.execute("DROP TYPE IF EXISTS relancecanal")
    op.execute("DROP TYPE IF EXISTS relancestatut")
