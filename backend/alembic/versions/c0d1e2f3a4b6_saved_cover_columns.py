"""saved cover columns

Revision ID: c0d1e2f3a4b6
Revises: a8b9c0d1e2f4
Create Date: 2026-12-24

ADDITIVE. Two nullable columns on ``carousel_creator_assets``:
``business_profile_key``, the company an image belongs to (NULL: the personal
profile), and ``hidden_at``, set while a saved cover is hidden from the choices.
The covers already stored take the company of the carousel they were made for.
``downgrade`` drops both columns.

Each step skips what is already there. Production runs no Alembic: the deploy adds
the same columns through ``rag_backend.scripts.saved_cover_columns``.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "c0d1e2f3a4b6"
down_revision = "a8b9c0d1e2f4"
branch_labels = None
depends_on = None

_TABLE = "carousel_creator_assets"
_COLUMNS = {
    "business_profile_key": sa.String(40),
    "hidden_at": sa.DateTime(timezone=True),
}
_FILL_COMPANY = """
    UPDATE carousel_creator_assets SET business_profile_key = (
        SELECT project.business_profile_key
        FROM carousel_cover_generations AS generation
        JOIN carousel_projects AS project ON project.id = generation.project_id
        WHERE generation.result_asset_id = carousel_creator_assets.id
        AND project.business_profile_key IS NOT NULL
        LIMIT 1
    )
    WHERE role = 'cover' AND business_profile_key IS NULL
"""


def _present() -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(_TABLE)}


def upgrade() -> None:
    """Add the missing columns, then fill the company of the stored covers."""
    present = _present()
    for name, kind in _COLUMNS.items():
        if name not in present:
            op.add_column(_TABLE, sa.Column(name, kind, nullable=True))
    op.execute(_FILL_COMPANY)


def downgrade() -> None:
    """Drop the columns that are there."""
    present = _present()
    for name in reversed(_COLUMNS):
        if name in present:
            op.drop_column(_TABLE, name)
