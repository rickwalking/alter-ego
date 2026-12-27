"""slide picture requests

Revision ID: f7e2a4c9b1d8
Revises: b6c7d8e9f0a2
Create Date: 2026-12-27

ADDITIVE. One new table, ``carousel_slide_picture_requests``: the pictures people asked
for on one slide in the editor, and what came of each.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "f7e2a4c9b1d8"
down_revision = "b6c7d8e9f0a2"
branch_labels = None
depends_on = None

_REQUESTS = "carousel_slide_picture_requests"
_BY_PROJECT = "ix_slide_picture_requests_project"
_ID_LENGTH = 36
_NAME_LENGTH = 64


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_REQUESTS))


def _name(column: str, *, nullable: bool = True) -> sa.Column[str]:
    return sa.Column(column, sa.String(_NAME_LENGTH), nullable=nullable)


def upgrade() -> None:
    """Create the table when it is missing."""
    if _has_table():
        return
    op.create_table(
        _REQUESTS,
        sa.Column("id", sa.String(_ID_LENGTH), nullable=False),
        sa.Column(
            "project_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slide_index", sa.Integer(), nullable=False),
        sa.Column(
            "user_id",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        _name("state", nullable=False),
        sa.Column("wish", sa.Text(), nullable=False),
        _name("style", nullable=False),
        _name("source"),
        _name("mode"),
        sa.Column("scene", sa.Text(), nullable=False),
        sa.Column("said", sa.Text(), nullable=False),
        _name("picture"),
        _name("problem"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("beat_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(_BY_PROJECT, _REQUESTS, ["project_id", "created_at"])


def downgrade() -> None:
    """Drop the table when it exists."""
    if _has_table():
        op.drop_table(_REQUESTS)
