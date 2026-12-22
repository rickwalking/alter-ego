"""carousel business profile

Revision ID: f6a7b8c9d0e2
Revises: e5f6a7b8c9d1
Create Date: 2026-12-22

ADDITIVE. Two nullable columns on ``carousel_projects``: the key of the business
profile a carousel was created with, and that profile frozen as JSON. NULL is a
carousel from before profiles existed. No row is changed.

Idempotent: the backend creates missing tables at startup and a deploy one-shot
adds the columns on prod, so upgrade skips an existing column and downgrade skips
a missing one.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "f6a7b8c9d0e2"
down_revision = "e5f6a7b8c9d1"
branch_labels = None
depends_on = None

_TABLE = "carousel_projects"
_KEY = "business_profile_key"
_SNAPSHOT = "business_profile_snapshot"


def _present() -> set[str]:
    columns = sa.inspect(op.get_bind()).get_columns(_TABLE)
    return {column["name"] for column in columns}


def upgrade() -> None:
    """Add the two columns."""
    present = _present()
    if _KEY not in present:
        op.add_column(_TABLE, sa.Column(_KEY, sa.String(40), nullable=True))
    if _SNAPSHOT not in present:
        op.add_column(_TABLE, sa.Column(_SNAPSHOT, sa.JSON(), nullable=True))


def downgrade() -> None:
    """Drop the two columns."""
    present = _present()
    for name in (_SNAPSHOT, _KEY):
        if name in present:
            op.drop_column(_TABLE, name)
