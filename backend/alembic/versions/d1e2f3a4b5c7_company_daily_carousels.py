"""company daily carousels

Revision ID: d1e2f3a4b5c7
Revises: b9c0d1e2f3a5
Create Date: 2026-12-25

ADDITIVE. One new table, ``company_daily_carousels``: how many carousels the users of a
company created on a day.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "d1e2f3a4b5c7"
down_revision = "b9c0d1e2f3a5"
branch_labels = None
depends_on = None

_TABLE = "company_daily_carousels"
_KEY_LENGTH = 64


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def upgrade() -> None:
    """Create the table when missing."""
    if _has_table(_TABLE):
        return
    op.create_table(
        _TABLE,
        sa.Column("company_key", sa.String(_KEY_LENGTH), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("created", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("company_key", "day"),
    )


def downgrade() -> None:
    """Drop the table when present."""
    if _has_table(_TABLE):
        op.drop_table(_TABLE)
