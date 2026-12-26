"""studio agents

Revision ID: d2e3f4a5b6c8
Revises: c0d1e2f3a4b6
Create Date: 2026-12-25

ADDITIVE. One new table, ``studio_agents``: the members of a studio's team that it
renamed or told how to work.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "d2e3f4a5b6c8"
down_revision = "c0d1e2f3a4b6"
branch_labels = None
depends_on = None

_TABLE = "studio_agents"
_KEY_LENGTH = 64
_ROLE_LENGTH = 16
_NAME_LENGTH = 40


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def upgrade() -> None:
    """Create the table when missing."""
    if _has_table(_TABLE):
        return
    op.create_table(
        _TABLE,
        sa.Column("company_key", sa.String(_KEY_LENGTH), nullable=False),
        sa.Column("role", sa.String(_ROLE_LENGTH), nullable=False),
        sa.Column("name", sa.String(_NAME_LENGTH), nullable=False),
        sa.Column("way_of_working", sa.Text(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("company_key", "role"),
    )


def downgrade() -> None:
    """Drop the table when present."""
    if _has_table(_TABLE):
        op.drop_table(_TABLE)
