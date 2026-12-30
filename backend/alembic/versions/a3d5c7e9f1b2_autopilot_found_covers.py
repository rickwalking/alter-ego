"""autopilot found covers

Revision ID: a3d5c7e9f1b2
Revises: b4e0a2d7f385
Create Date: 2026-12-30

ADDITIVE. One new table, ``autopilot_found_covers``: the searches a topic asked for, the
photos that fit it and what the owner chose for slide 1.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "a3d5c7e9f1b2"
down_revision = "b4e0a2d7f385"
branch_labels = None
depends_on = None

_TABLE = "autopilot_found_covers"
_DOCUMENT = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
_CHOICE_LENGTH = 16


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_TABLE))


def upgrade() -> None:
    """Create the table when it is missing."""
    if _has_table():
        return
    op.create_table(
        _TABLE,
        sa.Column("topic_candidate_id", sa.Uuid(), nullable=False),
        sa.Column("keywords", _DOCUMENT, nullable=False),
        sa.Column("searched", sa.Boolean(), nullable=False),
        sa.Column("photos", _DOCUMENT, nullable=False),
        sa.Column("shown", sa.Integer(), nullable=False),
        sa.Column("switches", sa.Integer(), nullable=False),
        sa.Column("choice", sa.String(_CHOICE_LENGTH), nullable=True),
        sa.Column("photo", _DOCUMENT, nullable=True),
        sa.Column("designed", _DOCUMENT, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("topic_candidate_id"),
        sa.ForeignKeyConstraint(
            ["topic_candidate_id"],
            ["topic_candidates.id"],
            name="fk_autopilot_found_covers_topic",
            ondelete="CASCADE",
        ),
    )


def downgrade() -> None:
    """Drop the table when it is there."""
    if _has_table():
        op.drop_table(_TABLE)
