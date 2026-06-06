"""Add EXPORT to ActionAudit enum

Revision ID: 0010_add_export_action_audit
Revises: 0009_add_parametres_societe
Create Date: 2026-06-05
"""
from alembic import op

revision = "0010_add_export_action_audit"
down_revision = "0009_add_parametres_societe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE actionaudit ADD VALUE IF NOT EXISTS 'EXPORT'")


def downgrade() -> None:
    pass
