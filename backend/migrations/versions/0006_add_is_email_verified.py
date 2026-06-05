"""TICKET-011 — is_email_verified sur users + fusion des têtes Alembic

Revision ID: 0006
Revises: 0005, 0ccdeae0814c
Create Date: 2026-06-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = ("0005", "0ccdeae0814c")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    users_cols = [c["name"] for c in inspector.get_columns("users")]

    if "is_email_verified" not in users_cols:
        op.add_column(
            "users",
            sa.Column(
                "is_email_verified",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )
        op.alter_column("users", "is_email_verified", server_default=None)
        op.execute(
            sa.text(
                "UPDATE users SET is_email_verified = true WHERE role::text = 'admin' OR role::text = 'ADMIN'"
            )
        )


def downgrade() -> None:
    op.drop_column("users", "is_email_verified")
