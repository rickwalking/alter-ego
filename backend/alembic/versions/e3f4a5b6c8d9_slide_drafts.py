"""slide drafts

Revision ID: e3f4a5b6c8d9
Revises: d2e3f4a5b6c8
Create Date: 2026-12-25

ADDITIVE. Two new tables: ``carousel_slide_drafts``, the slides a person is editing, and
``carousel_slide_draft_versions``, the versions kept of them.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "e3f4a5b6c8d9"
down_revision = "d2e3f4a5b6c8"
branch_labels = None
depends_on = None

_DRAFTS = "carousel_slide_drafts"
_VERSIONS = "carousel_slide_draft_versions"
_ID_LENGTH = 36
_BASED_ON_LENGTH = 32
_KIND_LENGTH = 16


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def _carousel() -> sa.Column[str]:
    return sa.Column(
        "project_id",
        sa.String(_ID_LENGTH),
        sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        nullable=False,
    )


def _saved() -> tuple[sa.Column[str], sa.Column[sa.DateTime]]:
    return (
        sa.Column(
            "saved_by",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
    )


def upgrade() -> None:
    """Create the tables that are missing."""
    if not _has_table(_DRAFTS):
        op.create_table(
            _DRAFTS,
            _carousel(),
            sa.Column("revision", sa.Integer(), nullable=False),
            sa.Column("based_on", sa.String(_BASED_ON_LENGTH), nullable=False),
            sa.Column("slides", sa.JSON(), nullable=True),
            *_saved(),
            sa.PrimaryKeyConstraint("project_id"),
        )
    if not _has_table(_VERSIONS):
        op.create_table(
            _VERSIONS,
            _carousel(),
            sa.Column("number", sa.Integer(), nullable=False),
            sa.Column("kind", sa.String(_KIND_LENGTH), nullable=False),
            sa.Column("based_on", sa.String(_BASED_ON_LENGTH), nullable=False),
            sa.Column("slides", sa.JSON(), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            *_saved(),
            sa.PrimaryKeyConstraint("project_id", "number"),
        )


def downgrade() -> None:
    """Drop the tables that exist."""
    for table in (_VERSIONS, _DRAFTS):
        if _has_table(table):
            op.drop_table(table)
