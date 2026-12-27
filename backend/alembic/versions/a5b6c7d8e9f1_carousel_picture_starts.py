"""carousel picture starts

Revision ID: a5b6c7d8e9f1
Revises: f4a5b6c8d9e0
Create Date: 2026-12-27

ADDITIVE. One new table, ``carousel_picture_starts``: a carousel whose pictures start by
themselves once its texts pass the checks, with why that stopped. A carousel made before
has no row and waits for a person, as it did.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "a5b6c7d8e9f1"
down_revision = "f4a5b6c8d9e0"
branch_labels = None
depends_on = None

_STARTS = "carousel_picture_starts"
_ID_LENGTH = 36
_PHASE_LENGTH = 50
_REASON_LENGTH = 32
_DETAIL_LENGTH = 200


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_STARTS))


def upgrade() -> None:
    """Create the table when it is missing."""
    if _has_table():
        return
    op.create_table(
        _STARTS,
        sa.Column(
            "project_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("is_on", sa.Boolean(), nullable=False),
        sa.Column(
            "set_by",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("set_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("stop_reason", sa.String(_REASON_LENGTH), nullable=True),
        sa.Column("stop_detail", sa.String(_DETAIL_LENGTH), nullable=True),
        sa.Column("stop_phase", sa.String(_PHASE_LENGTH), nullable=True),
        sa.Column("stop_version", sa.Integer(), nullable=True),
        sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_phase", sa.String(_PHASE_LENGTH), nullable=True),
        sa.Column("approved_version", sa.Integer(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("project_id"),
    )


def downgrade() -> None:
    """Drop the table when it exists."""
    if _has_table():
        op.drop_table(_STARTS)
