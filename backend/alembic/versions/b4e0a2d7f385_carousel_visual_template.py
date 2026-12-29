"""design family of a carousel

Revision ID: b4e0a2d7f385
Revises: a3d9f1c6e274
Create Date: 2026-12-29

ADDITIVE. ``carousel_projects.visual_template`` is the design family a person picked for
one carousel. NULL is a carousel drawn with its studio's template, as every carousel
before this. No row is changed.

Idempotent: the backend creates missing tables at startup and a deploy one-shot adds the
column on prod, so upgrade skips an existing column and downgrade a missing one.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "b4e0a2d7f385"
down_revision = "a3d9f1c6e274"
branch_labels = None
depends_on = None

_TABLE, _COLUMN = "carousel_projects", "visual_template"
_CHARS = 40


def _columns() -> set[str]:
    """The columns of the table; none when a partial database does not have it."""
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(_TABLE):
        return set()
    return {column["name"] for column in inspector.get_columns(_TABLE)}


def upgrade() -> None:
    """Add the column."""
    columns = _columns()
    if columns and _COLUMN not in columns:
        op.add_column(_TABLE, sa.Column(_COLUMN, sa.String(_CHARS), nullable=True))


def downgrade() -> None:
    """Drop the column."""
    if _COLUMN in _columns():
        op.drop_column(_TABLE, _COLUMN)
