"""user companies

Revision ID: b9c0d1e2f3a5
Revises: a8b9c0d1e2f4
Create Date: 2026-12-24

ADDITIVE. One new table, ``user_companies``: the company a user works for, one row per
user of a company. A user without a row belongs to the installation itself, so every
existing user stays as it is. Deleting the user deletes the row.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "b9c0d1e2f3a5"
down_revision = "a8b9c0d1e2f4"
branch_labels = None
depends_on = None

_TABLE = "user_companies"
_ID_LENGTH = 36
_KEY_LENGTH = 64


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def upgrade() -> None:
    """Create the table when missing."""
    if _has_table(_TABLE) or not _has_table("users"):
        return
    op.create_table(
        _TABLE,
        sa.Column(
            "user_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("company_key", sa.String(_KEY_LENGTH), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    """Drop the table when present."""
    if _has_table(_TABLE):
        op.drop_table(_TABLE)
