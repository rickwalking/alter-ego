"""Add the saved-cover columns to ``carousel_creator_assets`` on prod.

Prod does not run Alembic on deploy and bootstraps with ``create_all``, which
never adds a column to an existing table, so the columns of revision
``c0d1e2f3a4b6`` reach prod through this one-shot, run by the deploy. Both are
nullable without a default: no table rewrite. NULL means the personal profile, and a
cover that is not hidden.

Each run also gives a stored cover without a company the one of the carousel it was
made for. A cover whose carousel is gone, or has no company, stays a personal one.

``ADD COLUMN IF NOT EXISTS`` makes a second run a no-op, and a short lock timeout
makes a hand run with the stack up fail fast. A database without the table
(``create_all`` creates it whole) or that is not Postgres is left alone. The SQL
is fixed text, never built from input.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import structlog
from sqlalchemy import CursorResult, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

logger = structlog.get_logger(__name__)

ASSETS_TABLE = "carousel_creator_assets"
GENERATIONS_TABLE = "carousel_cover_generations"
COMPANY_COLUMN = "business_profile_key"
HIDDEN_COLUMN = "hidden_at"
COLUMN_DDL = {
    COMPANY_COLUMN: "VARCHAR(40) NULL",
    HIDDEN_COLUMN: "TIMESTAMP WITH TIME ZONE NULL",
}
POSTGRES_DIALECT = "postgresql"
REPORT_PREFIX = "saved cover columns"

_PRESENT_SQL = text(
    "SELECT column_name FROM information_schema.columns"
    " WHERE table_schema = current_schema() AND table_name = :table"
)
_LOCK_TIMEOUT_SQL = text("SET LOCAL lock_timeout = '5s'")
_ADD_COLUMNS_SQL = text(
    f"ALTER TABLE {ASSETS_TABLE} "
    + ", ".join(
        f"ADD COLUMN IF NOT EXISTS {name} {ddl}" for name, ddl in COLUMN_DDL.items()
    )
)
_FILL_COMPANY_SQL = text(
    "UPDATE carousel_creator_assets AS asset"
    " SET business_profile_key = project.business_profile_key"
    " FROM carousel_cover_generations AS generation"
    " JOIN carousel_projects AS project ON project.id = generation.project_id"
    " WHERE generation.result_asset_id = asset.id"
    " AND asset.role = 'cover'"
    " AND asset.business_profile_key IS NULL"
    " AND project.business_profile_key IS NOT NULL"
)


@dataclass(frozen=True)
class SavedCoverColumnsReport:
    """The columns absent before the run, whether it added them, and how many covers
    took a company.

    ``absent`` is None when there was no table to look at.
    """

    absent: tuple[str, ...] | None = None
    applied: bool = False
    filled: int = 0

    @property
    def missing(self) -> tuple[str, ...]:
        """The columns still absent after the run."""
        return () if self.applied else self.absent or ()


async def _columns(conn: AsyncConnection, table: str) -> set[str]:
    rows = await conn.execute(_PRESENT_SQL, {"table": table})
    return {str(name) for name in rows.scalars()}


async def _absent(conn: AsyncConnection) -> tuple[str, ...] | None:
    present = await _columns(conn, ASSETS_TABLE)
    if not present:
        return None
    return tuple(name for name in COLUMN_DDL if name not in present)


async def _fill_company(conn: AsyncConnection) -> int:
    """The company of the covers stored without one; how many took it."""
    if not await _columns(conn, GENERATIONS_TABLE):
        return 0
    return cast("CursorResult[object]", await conn.execute(_FILL_COMPANY_SQL)).rowcount


async def add_columns(engine: AsyncEngine) -> SavedCoverColumnsReport:
    """Add the absent columns, then fill the company, in one transaction."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return SavedCoverColumnsReport()
    async with engine.begin() as conn:
        absent = await _absent(conn)
        if absent is None:
            return SavedCoverColumnsReport()
        if absent:
            await conn.execute(_LOCK_TIMEOUT_SQL)
            await conn.execute(_ADD_COLUMNS_SQL)
        filled = await _fill_company(conn)
    logger.info("saved_cover_columns_applied", added=list(absent), filled=filled)
    return SavedCoverColumnsReport(absent=absent, applied=True, filled=filled)


async def check_columns(engine: AsyncEngine) -> SavedCoverColumnsReport:
    """Report the columns an existing table still lacks; changes nothing."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return SavedCoverColumnsReport()
    async with engine.connect() as conn:
        return SavedCoverColumnsReport(absent=await _absent(conn))


def describe(report: SavedCoverColumnsReport) -> str:
    """One line for the deploy log."""
    if report.absent is None:
        return f"{REPORT_PREFIX}: no Postgres {ASSETS_TABLE} table, nothing to do"
    names = ", ".join(report.absent) or "none"
    if not report.applied:
        return f"{REPORT_PREFIX}: missing {names}"
    return f"{REPORT_PREFIX}: added {names}; {report.filled} covers took a company"
