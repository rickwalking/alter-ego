"""Add the business profile, author and design columns on prod.

Prod does not run Alembic on deploy and bootstraps with ``create_all``, which
never adds a column to an existing table, so the columns of revision
``f6a7b8c9d0e2``, ``a3d9f1c6e274`` and ``b4e0a2d7f385`` reach prod through this
one-shot, run by the deploy. All are nullable without a default: no table rewrite,
and NULL means a personal carousel, one that signs as its studio, or one drawn with
its studio's template.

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
AUTHOR_COLUMN = "author_identity"
DESIGN_COLUMN = "visual_template"
COLUMN_DDL = {
    KEY_COLUMN: "VARCHAR(40) NULL",
    SNAPSHOT_COLUMN: "JSON NULL",
    AUTHOR_COLUMN: "JSON NULL",
    DESIGN_COLUMN: "VARCHAR(40) NULL",
}
PERSONAS_TABLE = "persona_profiles"
PERSONA_COLUMN = "public_identity"
TABLES = {PROJECTS_TABLE: COLUMN_DDL, PERSONAS_TABLE: {PERSONA_COLUMN: "JSON NULL"}}
POSTGRES_DIALECT = "postgresql"
REPORT_PREFIX = "business profile columns"

_PRESENT_SQL = text(
    "SELECT column_name FROM information_schema.columns"
    " WHERE table_schema = current_schema() AND table_name = :table"
)
_LOCK_TIMEOUT_SQL = text("SET LOCAL lock_timeout = '5s'")
_ADD_COLUMNS_SQL = {
    table: text(
        f"ALTER TABLE {table} "
        + ", ".join(
            f"ADD COLUMN IF NOT EXISTS {name} {ddl}" for name, ddl in columns.items()
        )
    )
    for table, columns in TABLES.items()
}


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


async def _absent(conn: AsyncConnection) -> dict[str, tuple[str, ...]]:
    """The columns each existing table lacks; a table that is not there is left out."""
    found: dict[str, tuple[str, ...]] = {}
    for table, columns in TABLES.items():
        rows = await conn.execute(_PRESENT_SQL, {"table": table})
        present = set(rows.scalars())
        if present:
            found[table] = tuple(name for name in columns if name not in present)
    return found


def _names(absent: dict[str, tuple[str, ...]]) -> tuple[str, ...] | None:
    if PROJECTS_TABLE not in absent:
        return None
    return tuple(name for names in absent.values() for name in names)


async def add_columns(engine: AsyncEngine) -> ProfileColumnsReport:
    """Add the absent columns, one statement for each table."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return ProfileColumnsReport()
    async with engine.begin() as conn:
        absent = await _absent(conn)
        for table, names in absent.items():
            if names:
                await conn.execute(_LOCK_TIMEOUT_SQL)
                await conn.execute(_ADD_COLUMNS_SQL[table])
    added = _names(absent)
    logger.info("business_profile_columns_applied", added=list(added or ()))
    return ProfileColumnsReport(absent=added, applied=True)


async def check_columns(engine: AsyncEngine) -> ProfileColumnsReport:
    """Report the columns an existing table still lacks; changes nothing."""
    if engine.dialect.name != POSTGRES_DIALECT:
        return ProfileColumnsReport()
    async with engine.connect() as conn:
        return ProfileColumnsReport(absent=_names(await _absent(conn)))


def describe(report: ProfileColumnsReport) -> str:
    """One line for the deploy log."""
    if report.absent is None:
        return f"{REPORT_PREFIX}: no Postgres {PROJECTS_TABLE} table, nothing to do"
    names = ", ".join(report.absent) or "none"
    return f"{REPORT_PREFIX}: {'added' if report.applied else 'missing'} {names}"
