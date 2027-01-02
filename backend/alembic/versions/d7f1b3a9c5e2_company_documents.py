"""the documents a company keeps for its carousels

Revision ID: d7f1b3a9c5e2
Revises: c5e8a2d7f940
Create Date: 2027-01-01

One new table. The backend creates missing tables at startup, so upgrade skips it when it
is there and downgrade when it is not. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "d7f1b3a9c5e2"
down_revision = "c5e8a2d7f940"
branch_labels = None
depends_on = None

_TABLE = "company_documents"
_KEY = "company_key"


def _has_table() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_TABLE))


def upgrade() -> None:
    """Create the table of the documents and their text."""
    if _has_table():
        return
    op.create_table(
        _TABLE,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(_KEY, sa.String(64), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("pages", sa.Integer(), nullable=True),
        sa.Column("characters", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(op.f("ix_company_documents_company_key"), _TABLE, [_KEY])


def downgrade() -> None:
    """Drop the table with every document in it."""
    if _has_table():
        op.drop_table(_TABLE)
