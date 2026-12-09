"""autopilot site publish schedules

Revision ID: e5f6a7b8c9d1
Revises: d4e5f6a7b8c0
Create Date: 2026-12-09

ADDITIVE. One new table, ``autopilot_site_publish_schedules``: the publish time
of a carousel without an autopilot run, scheduled from the dashboard publish
page. No existing table or column is touched. ``downgrade`` drops the table.

Idempotent: the backend creates missing tables at startup, so upgrade skips an
existing table and downgrade skips a missing one.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "e5f6a7b8c9d1"
down_revision = "d4e5f6a7b8c0"
branch_labels = None
depends_on = None

_TABLE = "autopilot_site_publish_schedules"
_INDEX = "ix_autopilot_site_publish_schedules_scheduled_at"
_FK = "fk_autopilot_site_publish_schedules_carousel_project"


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def upgrade() -> None:
    """Create the schedules table and its time index."""
    if _has_table(_TABLE):
        return
    op.create_table(
        _TABLE,
        sa.Column("carousel_project_id", sa.String(36), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["carousel_project_id"],
            ["carousel_projects.id"],
            name=_FK,
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("carousel_project_id"),
    )
    op.create_index(_INDEX, _TABLE, ["scheduled_at"])


def downgrade() -> None:
    """Drop the schedules table."""
    if _has_table(_TABLE):
        op.drop_table(_TABLE)
