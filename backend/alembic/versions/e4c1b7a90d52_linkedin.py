"""linkedin connections and posts

Revision ID: e4c1b7a90d52
Revises: b6c7d8e9f0a2
Create Date: 2026-12-27

ADDITIVE. Three new tables: ``linkedin_connections`` (the profile of a company, with an
encrypted token), ``linkedin_visits`` (people on their way to LinkedIn and back) and
``linkedin_posts`` (the post of one carousel in one language).

The backend creates missing tables at startup, so upgrade skips an existing table and
downgrade skips a missing one. No deploy one-shot is needed.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "e4c1b7a90d52"
down_revision = "b6c7d8e9f0a2"
branch_labels = None
depends_on = None

_CONNECTIONS = "linkedin_connections"
_VISITS = "linkedin_visits"
_POSTS = "linkedin_posts"
_USER = "users.id"
_ID = sa.String(36)
_KEY = sa.String(64)
_WORD = sa.String(32)
_MOMENT = sa.DateTime(timezone=True)


def _has_table(name: str) -> bool:
    return bool(sa.inspect(op.get_bind()).has_table(name))


def _person(name: str) -> sa.Column[str]:
    return sa.Column(
        name, _ID, sa.ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )


def _create_connections() -> None:
    op.create_table(
        _CONNECTIONS,
        sa.Column("company_key", _KEY, nullable=False),
        sa.Column("member_id", sa.String(100), nullable=False),
        sa.Column("member_name", sa.String(200), nullable=False),
        sa.Column("encrypted_token", sa.Text(), nullable=False),
        sa.Column("ends_at", _MOMENT, nullable=False),
        _person("connected_by"),
        sa.Column("connected_at", _MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("company_key"),
    )


def _create_visits() -> None:
    op.create_table(
        _VISITS,
        sa.Column("state_hash", _KEY, nullable=False),
        sa.Column(
            "user_id", _ID, sa.ForeignKey(_USER, ondelete="CASCADE"), nullable=False
        ),
        sa.Column("company_key", _KEY, nullable=False),
        sa.Column("started_at", _MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("state_hash"),
    )


def _create_posts() -> None:
    op.create_table(
        _POSTS,
        sa.Column(
            "project_id",
            _ID,
            sa.ForeignKey("carousel_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("company_key", _KEY, nullable=False),
        sa.Column("state", _WORD, nullable=False),
        sa.Column("scheduled_at", _MOMENT, nullable=False),
        sa.Column("claim_id", _ID, nullable=True),
        sa.Column("claimed_at", _MOMENT, nullable=True),
        sa.Column("posting_at", _MOMENT, nullable=True),
        sa.Column("urn", sa.String(200), nullable=True),
        sa.Column("problem", _WORD, nullable=True),
        _person("asked_by"),
        sa.Column("changed_at", _MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("project_id", "language"),
    )


_TABLES = {
    _CONNECTIONS: _create_connections,
    _VISITS: _create_visits,
    _POSTS: _create_posts,
}


def upgrade() -> None:
    """Create the tables that are missing."""
    for name, create in _TABLES.items():
        if not _has_table(name):
            create()


def downgrade() -> None:
    """Drop the tables that exist."""
    for name in reversed(_TABLES):
        if _has_table(name):
            op.drop_table(name)
