"""author identity of personas and carousels

Revision ID: a3d9f1c6e274
Revises: f7e2a4c9b1d8
Create Date: 2026-12-28

ADDITIVE. ``persona_profiles.public_identity`` is how a persona signs, and
``carousel_projects.author_identity`` that identity frozen on a new carousel. NULL is a
carousel that signs as its studio, as every carousel before this. No row is changed.

Idempotent: the backend creates missing tables at startup and a deploy one-shot adds the
columns on prod, so upgrade skips an existing column and downgrade a missing one.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "a3d9f1c6e274"
down_revision = "f7e2a4c9b1d8"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("carousel_projects", "author_identity"),
    ("persona_profiles", "public_identity"),
)


def _columns_of(table: str) -> set[str]:
    """The columns of the table; none when a partial database does not have it."""
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table):
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    """Add the two columns."""
    for table, name in _COLUMNS:
        columns = _columns_of(table)
        if columns and name not in columns:
            op.add_column(table, sa.Column(name, sa.JSON(), nullable=True))


def downgrade() -> None:
    """Drop the two columns."""
    for table, name in _COLUMNS:
        if name in _columns_of(table):
            op.drop_column(table, name)
