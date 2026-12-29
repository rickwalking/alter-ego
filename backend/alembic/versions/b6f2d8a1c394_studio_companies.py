"""studio companies, their invitations, limits and use

Revision ID: b6f2d8a1c394
Revises: a3d9f1c6e274
Create Date: 2026-12-29

Four new tables. ``company_usage`` replaces ``company_daily_carousels``, which is
dropped: it only counted the carousels of the current day.

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "b6f2d8a1c394"
down_revision = "a3d9f1c6e274"
branch_labels = None
depends_on = None

_KEY = 64
_OLD = "company_daily_carousels"


def _moment(name: str, *, nullable: bool = False, now: bool = False) -> sa.Column:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        nullable=nullable,
        server_default=sa.func.now() if now else None,
    )


def _tables() -> dict[str, tuple[sa.schema.SchemaItem, ...]]:
    return {
        "studio_companies": (
            sa.Column("company_key", sa.String(_KEY), primary_key=True),
            sa.Column("answers", sa.JSON(), nullable=False),
            _moment("created_at", now=True),
            _moment("updated_at", now=True),
        ),
        "company_invitations": (
            sa.Column("company_key", sa.String(_KEY), primary_key=True),
            sa.Column("name", sa.String(60), nullable=False),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("invited_by", sa.String(36), nullable=False),
            _moment("created_at"),
            _moment("expires_at"),
            _moment("used_at", nullable=True),
        ),
        "company_limits": (
            sa.Column("company_key", sa.String(_KEY), primary_key=True),
            sa.Column("carousels_per_day", sa.Integer(), nullable=True),
            sa.Column("carousels_per_month", sa.Integer(), nullable=True),
            sa.Column("images_per_day", sa.Integer(), nullable=True),
            sa.Column("requests_per_day", sa.Integer(), nullable=True),
            sa.Column("people", sa.Integer(), nullable=True),
            sa.Column("autopilot", sa.Boolean(), nullable=False),
            sa.Column("paused", sa.Boolean(), nullable=False),
        ),
        "company_usage": (
            sa.Column("company_key", sa.String(_KEY), primary_key=True),
            sa.Column("kind", sa.String(24), primary_key=True),
            sa.Column("starts_on", sa.Date(), primary_key=True),
            sa.Column("used", sa.Integer(), nullable=False),
        ),
    }


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def upgrade() -> None:
    """Create the four tables and drop the one they replace."""
    for name, columns in _tables().items():
        if not _has_table(name):
            op.create_table(name, *columns)
    if _has_table(_OLD):
        op.drop_table(_OLD)


def downgrade() -> None:
    """Drop the four tables and bring the old one back, empty."""
    for name in reversed(_tables()):
        if _has_table(name):
            op.drop_table(name)
    if not _has_table(_OLD):
        op.create_table(
            _OLD,
            sa.Column("company_key", sa.String(_KEY), nullable=False),
            sa.Column("day", sa.Date(), nullable=False),
            sa.Column("created", sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint("company_key", "day"),
        )
