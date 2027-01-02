"""the insurer's approvals of what a company publishes

Revision ID: f1d5b7c3e9a2
Revises: e9c4a6b2d8f1
Create Date: 2027-01-02

One new table. The backend creates missing tables at startup, so upgrade skips it when it
is there and downgrade when it is not. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "f1d5b7c3e9a2"
down_revision = "e9c4a6b2d8f1"
branch_labels = None
depends_on = None

_TABLE = "company_insurer_approvals"
_CAROUSEL = "carousel_project_id"


def _is_there() -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(_TABLE))


def upgrade() -> None:
    """Create the approvals."""
    if _is_there():
        return
    op.create_table(
        _TABLE,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            _CAROUSEL,
            sa.String(36),
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("company_key", sa.String(64), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("insurer", sa.String(255), nullable=False),
        sa.Column("approver_name", sa.String(255), nullable=False),
        sa.Column("approver_role", sa.String(255), nullable=False),
        sa.Column("approved_on", sa.Date(), nullable=False),
        sa.Column("recorded_by", sa.String(36), nullable=False),
        sa.Column("recorded_by_name", sa.String(255), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("proof", sa.LargeBinary(), nullable=False),
        sa.Column("proof_sha256", sa.String(64), nullable=False),
        sa.Column("proof_size", sa.Integer(), nullable=False),
        sa.Column("proof_kind", sa.String(32), nullable=False),
        sa.Column("proof_name", sa.String(255), nullable=False),
        sa.Column("withdrawn_by", sa.String(36), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(op.f(f"ix_{_TABLE}_{_CAROUSEL}"), _TABLE, [_CAROUSEL])


def downgrade() -> None:
    """Drop it, with every approval in it."""
    if _is_there():
        op.drop_table(_TABLE)
