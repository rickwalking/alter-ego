"""carousel site removals

Revision ID: b6c7d8e9f0a2
Revises: a5b6c7d8e9f1
Create Date: 2026-12-27

ADDITIVE. One new table, ``carousel_site_removals``: the published carousels a person
took off the site, with who did it and when.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "b6c7d8e9f0a2"
down_revision = "a5b6c7d8e9f1"
branch_labels = None
depends_on = None

_REMOVALS = "carousel_site_removals"
_ID_LENGTH = 36


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_REMOVALS))


def upgrade() -> None:
    """Create the table when it is missing."""
    if _has_table():
        return
    op.create_table(
        _REMOVALS,
        sa.Column(
            "project_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "removed_by",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("project_id"),
    )


def downgrade() -> None:
    """Drop the table when it exists."""
    if _has_table():
        op.drop_table(_REMOVALS)
