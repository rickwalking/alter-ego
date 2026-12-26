"""dashboard autopilot

Revision ID: f4a5b6c8d9e0
Revises: e3f4a5b6c8d9
Create Date: 2026-12-26

ADDITIVE. Two new tables: ``carousel_autopilot``, the switch of a carousel with why it
stopped, and ``studio_autopilot_defaults``, whether new carousels of a studio start
with it on.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "f4a5b6c8d9e0"
down_revision = "e3f4a5b6c8d9"
branch_labels = None
depends_on = None

_SWITCHES = "carousel_autopilot"
_DEFAULTS = "studio_autopilot_defaults"
_ID_LENGTH = 36
_KEY_LENGTH = 64
_PHASE_LENGTH = 50
_REASON_LENGTH = 32
_DETAIL_LENGTH = 200


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def _switch() -> tuple[sa.Column[bool], sa.Column[str], sa.Column[sa.DateTime]]:
    return (
        sa.Column("is_on", sa.Boolean(), nullable=False),
        sa.Column(
            "set_by",
            sa.String(_ID_LENGTH),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("set_at", sa.DateTime(timezone=True), nullable=False),
    )


def upgrade() -> None:
    """Create the tables that are missing."""
    if not _has_table(_SWITCHES):
        op.create_table(
            _SWITCHES,
            sa.Column(
                "project_id",
                sa.String(_ID_LENGTH),
                sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            *_switch(),
            sa.Column("stop_reason", sa.String(_REASON_LENGTH), nullable=True),
            sa.Column("stop_detail", sa.String(_DETAIL_LENGTH), nullable=True),
            sa.Column("stop_phase", sa.String(_PHASE_LENGTH), nullable=True),
            sa.Column("stop_version", sa.Integer(), nullable=True),
            sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("approved_phase", sa.String(_PHASE_LENGTH), nullable=True),
            sa.Column("approved_version", sa.Integer(), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint("project_id"),
        )
    if not _has_table(_DEFAULTS):
        op.create_table(
            _DEFAULTS,
            sa.Column("company_key", sa.String(_KEY_LENGTH), nullable=False),
            *_switch(),
            sa.PrimaryKeyConstraint("company_key"),
        )


def downgrade() -> None:
    """Drop the tables that exist."""
    for table in (_DEFAULTS, _SWITCHES):
        if _has_table(table):
            op.drop_table(table)
