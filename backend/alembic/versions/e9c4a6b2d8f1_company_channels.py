"""the channels a company connected and what it publishes there

Revision ID: e9c4a6b2d8f1
Revises: d7f1b3a9c5e2
Create Date: 2027-01-02

Two new tables. The backend creates missing tables at startup, so upgrade skips one that
is there and downgrade one that is not. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "e9c4a6b2d8f1"
down_revision = "d7f1b3a9c5e2"
branch_labels = None
depends_on = None

_CHANNELS = "company_channels"
_PUBLICATIONS = "company_publications"
_KEY = "company_key"


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def _moment(name: str, *, nullable: bool = True) -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _create_channels() -> None:
    op.create_table(
        _CHANNELS,
        sa.Column(_KEY, sa.String(64), primary_key=True),
        sa.Column("channel", sa.String(24), primary_key=True),
        sa.Column("sealed_token", sa.Text(), nullable=False),
        sa.Column("account_id", sa.String(64), nullable=False),
        sa.Column("account_name", sa.String(255), nullable=False),
        sa.Column("connected_by", sa.String(36), nullable=False),
        sa.Column("connected_by_name", sa.String(255), nullable=False),
        _moment("connected_at", nullable=False),
        _moment("expires_at", nullable=False),
        _moment("renewed_at"),
        _moment("renewal_tried_at"),
        sa.Column("renewal_problem", sa.String(64), nullable=True),
        sa.Column("problem", sa.String(64), nullable=True),
        sa.Column("automatic", sa.Boolean(), nullable=False),
    )


def _create_publications() -> None:
    op.create_table(
        _PUBLICATIONS,
        sa.Column(
            "carousel_project_id",
            sa.String(36),
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("channel", sa.String(24), primary_key=True),
        sa.Column(_KEY, sa.String(64), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("origin", sa.String(24), nullable=False),
        sa.Column("asked_by", sa.String(36), nullable=True),
        _moment("due_at"),
        sa.Column("scheduled", sa.Boolean(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("problem", sa.String(64), nullable=True),
        _moment("claimed_at"),
        sa.Column("account_id", sa.String(64), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("container_id", sa.String(64), nullable=True),
        _moment("container_at"),
        sa.Column("pictures_key", sa.String(64), nullable=True, unique=True),
        _moment("pictures_until"),
        sa.Column("post_id", sa.String(64), nullable=True),
        sa.Column("permalink", sa.Text(), nullable=True),
        _moment("published_at"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(op.f("ix_company_publications_company_key"), _PUBLICATIONS, [_KEY])


def upgrade() -> None:
    """Create the connections and the publications of the companies."""
    if not _has_table(_CHANNELS):
        _create_channels()
    if not _has_table(_PUBLICATIONS):
        _create_publications()


def downgrade() -> None:
    """Drop both, with every connection in them."""
    for name in (_PUBLICATIONS, _CHANNELS):
        if _has_table(name):
            op.drop_table(name)
