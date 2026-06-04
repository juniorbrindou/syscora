"""Initial schema — all tables

Revision ID: 0001
Revises:
Create Date: 2026-06-04

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── users ─────────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("email", sa.String(255), unique=True, index=True, nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("admin", "comptable", "manager", name="roleenum"), nullable=False, server_default="comptable"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── blacklisted_tokens ────────────────────────────────────────────────────
    op.create_table(
        "blacklisted_tokens",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("token", sa.String(500), unique=True, index=True, nullable=False),
        sa.Column("blacklisted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    # ── audit_logs ────────────────────────────────────────────────────────────
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.Enum("CREATE", "UPDATE", "DELETE", "LOGIN", "LOGOUT", name="actionaudit"), nullable=False),
        sa.Column("resource_type", sa.String(100), nullable=False),
        sa.Column("resource_id", sa.String(50), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── Plan Comptable ─────────────────────────────────────────────────────────
    op.create_table(
        "classes_comptables",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("numero", sa.Integer(), unique=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
    )

    op.create_table(
        "comptes_generaux",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("numero", sa.String(10), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("type", sa.Enum("ACTIF", "PASSIF", "CHARGE", "PRODUIT", "BILAN", name="typecomptegeneral"), nullable=False),
        sa.Column("classe_id", sa.Integer(), sa.ForeignKey("classes_comptables.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "taux_tva",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("taux", sa.Float(), nullable=False),
        sa.Column("libelle", sa.String(100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── Analytique ────────────────────────────────────────────────────────────
    op.create_table(
        "comptes_analytiques",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("type", sa.Enum("CHARGE", "PRODUIT", "NEUTRE", name="typecompte"), nullable=False, server_default="CHARGE"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "axes_analytiques",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("type", sa.Enum("CENTRE_COUT", "PROJET", "DEPARTEMENT", name="typeaxe"), nullable=False, server_default="CENTRE_COUT"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "sections_analytiques",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(30), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "ecritures_analytiques",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("reference", sa.String(50), unique=True, index=True, nullable=False),
        sa.Column("date_ecriture", sa.DateTime(timezone=True), nullable=False),
        sa.Column("libelle", sa.Text(), nullable=False),
        sa.Column("montant", sa.Float(), nullable=False),
        sa.Column("sens", sa.Enum("DEBIT", "CREDIT", name="sensecriture"), nullable=False),
        sa.Column("devise", sa.String(3), nullable=False, server_default="EUR"),
        sa.Column("compte_id", sa.Integer(), sa.ForeignKey("comptes_analytiques.id"), nullable=False),
        sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "repartitions_analytiques",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("ecriture_id", sa.Integer(), sa.ForeignKey("ecritures_analytiques.id"), unique=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "repartition_lignes",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("repartition_id", sa.Integer(), sa.ForeignKey("repartitions_analytiques.id"), nullable=False),
        sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=False),
        sa.Column("section_id", sa.Integer(), sa.ForeignKey("sections_analytiques.id"), nullable=True),
        sa.Column("pourcentage", sa.Numeric(5, 2), nullable=False),
        sa.Column("montant_reparti", sa.Numeric(15, 2), nullable=False),
    )

    # ── Grand Livre ───────────────────────────────────────────────────────────
    op.create_table(
        "journaux",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(10), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(100), nullable=False),
        sa.Column("type", sa.Enum("ACHATS", "VENTES", "BANQUE", "CAISSE", "OPERATIONS_DIVERSES", name="typejournal"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "ecritures_grand_livre",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("reference", sa.String(50), unique=True, index=True, nullable=False),
        sa.Column("date_ecriture", sa.DateTime(timezone=True), nullable=False),
        sa.Column("libelle", sa.Text(), nullable=False),
        sa.Column("journal_id", sa.Integer(), sa.ForeignKey("journaux.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "lignes_ecriture",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("ecriture_id", sa.Integer(), sa.ForeignKey("ecritures_grand_livre.id"), nullable=False),
        sa.Column("compte_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=False),
        sa.Column("libelle", sa.String(200), nullable=True),
        sa.Column("debit", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("credit", sa.Numeric(15, 2), nullable=False, server_default="0"),
    )

    # ── Tiers & Facturation ───────────────────────────────────────────────────
    op.create_table(
        "tiers",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("raison_sociale", sa.String(200), nullable=False),
        sa.Column("type", sa.Enum("CLIENT", "FOURNISSEUR", "LES_DEUX", name="typetiers"), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("telephone", sa.String(20), nullable=True),
        sa.Column("adresse", sa.Text(), nullable=True),
        sa.Column("siret", sa.String(14), nullable=True),
        sa.Column("compte_client_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=True),
        sa.Column("compte_fournisseur_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "factures",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("numero", sa.String(30), unique=True, index=True, nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("statut", sa.String(20), nullable=False, server_default="BROUILLON"),
        sa.Column("tiers_id", sa.Integer(), sa.ForeignKey("tiers.id"), nullable=False),
        sa.Column("date_facture", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_echeance", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reference_externe", sa.String(100), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("total_ht", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("total_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("total_ttc", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "lignes_facture",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("facture_id", sa.Integer(), sa.ForeignKey("factures.id"), nullable=False),
        sa.Column("designation", sa.String(500), nullable=False),
        sa.Column("quantite", sa.Numeric(10, 4), nullable=False),
        sa.Column("prix_unitaire_ht", sa.Numeric(15, 4), nullable=False),
        sa.Column("montant_ht", sa.Numeric(15, 2), nullable=False),
        sa.Column("montant_tva", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("montant_ttc", sa.Numeric(15, 2), nullable=False),
        sa.Column("taux_tva_id", sa.Integer(), sa.ForeignKey("taux_tva.id"), nullable=False),
    )

    # ── Budget ────────────────────────────────────────────────────────────────
    op.create_table(
        "budgets",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("exercice", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(20), nullable=False, server_default="ANNUEL"),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "lignes_budget",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("budget_id", sa.Integer(), sa.ForeignKey("budgets.id"), nullable=False),
        sa.Column("compte_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=False),
        sa.Column("axe_id", sa.Integer(), sa.ForeignKey("axes_analytiques.id"), nullable=True),
        sa.Column("montant_prevu", sa.Numeric(15, 2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
    )

    # ── Trésorerie ────────────────────────────────────────────────────────────
    op.create_table(
        "comptes_bancaires",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("code", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("iban", sa.String(34), nullable=True),
        sa.Column("bic", sa.String(11), nullable=True),
        sa.Column("compte_gl_id", sa.Integer(), sa.ForeignKey("comptes_generaux.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "transactions_bancaires",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("compte_bancaire_id", sa.Integer(), sa.ForeignKey("comptes_bancaires.id"), nullable=False),
        sa.Column("date_operation", sa.String(10), nullable=False),
        sa.Column("date_valeur", sa.String(10), nullable=True),
        sa.Column("libelle", sa.String(500), nullable=False),
        sa.Column("montant", sa.Numeric(15, 2), nullable=False),
        sa.Column("sens", sa.String(6), nullable=False),
        sa.Column("reference_banque", sa.String(100), nullable=True, index=True),
        sa.Column("is_reconciled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("ecriture_gl_id", sa.Integer(), sa.ForeignKey("ecritures_grand_livre.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── Périodes comptables ───────────────────────────────────────────────────
    op.create_table(
        "periodes_comptables",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("libelle", sa.String(200), nullable=False),
        sa.Column("exercice", sa.Integer(), nullable=False),
        sa.Column("mois_debut", sa.Integer(), nullable=False),
        sa.Column("mois_fin", sa.Integer(), nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("periodes_comptables")
    op.drop_table("transactions_bancaires")
    op.drop_table("comptes_bancaires")
    op.drop_table("lignes_budget")
    op.drop_table("budgets")
    op.drop_table("lignes_facture")
    op.drop_table("factures")
    op.drop_table("tiers")
    op.drop_table("lignes_ecriture")
    op.drop_table("ecritures_grand_livre")
    op.drop_table("journaux")
    op.drop_table("repartition_lignes")
    op.drop_table("repartitions_analytiques")
    op.drop_table("ecritures_analytiques")
    op.drop_table("sections_analytiques")
    op.drop_table("axes_analytiques")
    op.drop_table("comptes_analytiques")
    op.drop_table("taux_tva")
    op.drop_table("comptes_generaux")
    op.drop_table("classes_comptables")
    op.drop_table("audit_logs")
    op.drop_table("blacklisted_tokens")
    op.drop_table("users")
