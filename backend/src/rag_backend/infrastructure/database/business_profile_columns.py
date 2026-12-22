"""Add the business profile columns to ``carousel_projects`` on prod.

Prod does not run Alembic on deploy and bootstraps with ``create_all``, which
never adds a column to an existing table, so the columns of revision
``f6a7b8c9d0e2`` reach prod through this one-shot, run by the deploy. Both are
nullable without a default: no table rewrite, and NULL means a personal carousel.

``ADD COLUMN IF NOT EXISTS`` makes a second run a no-op, and a short lock timeout
makes a hand run with the stack up fail fast. A database without the table
(``create_all`` creates it whole) or that is not Postgres is left alone. The SQL
is fixed text, never built from input.
"""

from __future__ import annotations

from dataclasses import dataclass

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

logger = structlog.get_logger(__name__)

PROJECTS_TABLE = "carousel_projects"
KEY_COLUMN = "business_profile_key"
SNAPSHOT_COLUMN = "business_profile_snapshot"
COLUMN_DDL = {KEY_COLUMN: "VARCHAR(40) NULL", SNAPSHOT_COLUMN: "JSON NULL"}
POSTGRES_DIALECT = "postgresql"
REPORT_PREFIX = "business profile columns"

_PRESENT_SQL = text(
    "SELECT column_name FROM information_schema.columns"
    " WHERE table_schema = current_schema() AND table_name = :table"
)
_LOCK_TIMEOUT_SQL = text("SET LOCAL lock_timeout = '5s'")
_ADD_COLUMNS_SQL = text(
    f"ALTER TABLE {PROJECTS_TABLE} "
    + ", ".join(
        f"ADD COLUMN IF NOT EXISTS {name} {ddl}" for name, ddl in COLUMN_DDL.items()
    )
)


@dataclass(frozen=True)
class ProfileColumnsReport:
    """The columns absent before the run, and whether the run added them.

    ``absent`` is None when there was no table to look at.
    """

    absent: tuple[str, ...] | None = None
    applied: bool = False

    @property
    def missing(self) -> tuple[str, ...]:
        """The columns still absent after the run."""
        return () if self.applied else self.absent or ()


async def _absent(conn: AsyncConnection) -> tuple[str, ...] | None:
    rows = await conn.execute(_PRESENT_SQL, {"table": PROJECTS_TABLE})
    present = set(rows.scalars())
    if not present:
        return None
    return tuple(name for name in COLUMN_DDL if name not in present)


async def add_columns(engine: AsyncEngine) -> ProfileColumnsReport:
    """Add the absent columns in one statement."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return ProfileColumnsReport()
    async with engine.begin() as conn:
        absent = await _absent(conn)
        if absent:
            await conn.execute(_LOCK_TIMEOUT_SQL)
            await conn.execute(_ADD_COLUMNS_SQL)
    logger.info("business_profile_columns_applied", added=list(absent or ()))
    return ProfileColumnsReport(absent=absent, applied=True)


async def check_columns(engine: AsyncEngine) -> ProfileColumnsReport:
    """Report the columns an existing table still lacks; changes nothing."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return ProfileColumnsReport()
    async with engine.connect() as conn:
        return ProfileColumnsReport(absent=await _absent(conn))


def describe(report: ProfileColumnsReport) -> str:
    """One line for the deploy log."""
    if report.absent is None:
        return f"{REPORT_PREFIX}: no Postgres {PROJECTS_TABLE} table, nothing to do"
    names = ", ".join(report.absent) or "none"
    return f"{REPORT_PREFIX}: {'added' if report.applied else 'missing'} {names}"
