"""the quality rubrics a company made

Revision ID: c5e8a2d7f940
Revises: a3d5c7e9f1b2
Create Date: 2027-01-01

One new table. The backend creates missing tables at startup, so upgrade skips it when it
is there and downgrade when it is not. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "c5e8a2d7f940"
down_revision = "a3d5c7e9f1b2"
branch_labels = None
depends_on = None

_TABLE = "company_rubrics"
_KEY = "company_key"


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_TABLE))


def upgrade() -> None:
    """Create the table that says whose a rubric is."""
    if _has_table():
        return
    op.create_table(
        _TABLE,
        sa.Column(
            "rubric_id",
            sa.String(36),
            sa.ForeignKey("quality_rubrics.id"),
            primary_key=True,
        ),
        sa.Column(_KEY, sa.String(64), nullable=False),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(op.f("ix_company_rubrics_company_key"), _TABLE, [_KEY])


def downgrade() -> None:
    """Drop the table; the rubrics themselves stay."""
    if _has_table():
        op.drop_table(_TABLE)
