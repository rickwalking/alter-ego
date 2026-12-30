"""The profile columns one-shot on Postgres.

Gherkin: tests/features/business_profile_snapshot.feature. Skipped unless
``DATABASE_URL`` points at Postgres (CI's backend test job does).
"""

from __future__ import annotations

import argparse
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from rag_backend.scripts.business_profile_columns import (
    EXIT_OK,
    EXIT_VERIFY_FAILED,
    run_modes,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres

_PREFIX = "business profile columns:"
_BOTH = argparse.Namespace(apply=True, verify=True)
_VERIFY = argparse.Namespace(apply=False, verify=True)
_NAMES = (
    "business_profile_key, business_profile_snapshot, author_identity,"
    " visual_template, public_identity"
)
_ROW_SQL = text(
    "SELECT id, business_profile_key, business_profile_snapshot FROM carousel_projects"
)


@asynccontextmanager
async def _projects_before_the_change() -> AsyncIterator[AsyncEngine]:
    async with isolated_schema([]) as engine:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE TABLE carousel_projects (id VARCHAR(36))"))
            await conn.execute(text("CREATE TABLE persona_profiles (id VARCHAR(36))"))
            await conn.execute(text("INSERT INTO carousel_projects VALUES ('a')"))
        yield engine


def _report_lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    lines = capsys.readouterr().out.splitlines()
    return [line for line in lines if line.startswith(_PREFIX)]


# Scenario: The profile columns are added once
@requires_postgres
async def test_a_second_run_adds_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    async with _projects_before_the_change() as engine:
        first = await run_modes(engine, _BOTH)
        first_lines = _report_lines(capsys)
        second = await run_modes(engine, _BOTH)
        second_lines = _report_lines(capsys)
        async with engine.connect() as conn:
            rows = [tuple(row) for row in await conn.execute(_ROW_SQL)]

    assert (first, second) == (EXIT_OK, EXIT_OK)
    assert first_lines == [f"{_PREFIX} added {_NAMES}", f"{_PREFIX} missing none"]
    assert second_lines == [f"{_PREFIX} added none", f"{_PREFIX} missing none"]
    assert rows == [("a", None, None)]


# Scenario: Verify fails while a profile column is missing
@requires_postgres
async def test_verify_names_the_missing_columns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async with _projects_before_the_change() as engine:
        code = await run_modes(engine, _VERIFY)
    assert code == EXIT_VERIFY_FAILED
    assert f"missing {_NAMES}" in capsys.readouterr().out


# Scenario: The profile columns one-shot leaves other databases alone
@requires_postgres
async def test_a_database_without_the_table_is_left_alone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async with isolated_schema([]) as engine:
        code = await run_modes(engine, _BOTH)
    assert code == EXIT_OK
    assert capsys.readouterr().out.count("nothing to do") == 2
