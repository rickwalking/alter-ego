"""carousel cover scenes

Revision ID: a8b9c0d1e2f4
Revises: f6a7b8c9d0e2
Create Date: 2026-12-23

ADDITIVE. One new table, ``carousel_cover_scenes``: the written scene of an
automatic slide-1 cover (place, clothes, pose, angle, light and the brief), one
row per generation. The next automatic covers read the latest ones to stay away
from them. Deleting the generation deletes its row. No existing table or column
is altered or dropped. ``downgrade`` drops the table.

The backend creates missing tables at startup, so upgrade skips an existing
table and downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "a8b9c0d1e2f4"
down_revision = "f6a7b8c9d0e2"
branch_labels = None
depends_on = None

_TABLE = "carousel_cover_scenes"
_ID_LENGTH = 36
_FIELD_LENGTH = 160
_FIELDS = ("location", "wardrobe", "pose", "angle", "light")


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_TABLE))


def upgrade() -> None:
    """Create the scenes table when missing."""
    if _has_table():
        return
    op.create_table(
        _TABLE,
        sa.Column(
            "generation_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("carousel_cover_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        *(
            sa.Column(name, sa.String(_FIELD_LENGTH), nullable=False)
            for name in _FIELDS
        ),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("generation_id"),
    )


def downgrade() -> None:
    """Drop the scenes table when present."""
    if _has_table():
        op.drop_table(_TABLE)
