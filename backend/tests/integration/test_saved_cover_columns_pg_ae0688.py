"""The saved-cover columns one-shot on Postgres.

Gherkin: tests/features/saved_covers_ae0688.feature. Skipped unless
``DATABASE_URL`` points at Postgres (CI's backend test job does).
"""

from __future__ import annotations

import argparse
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from rag_backend.scripts.saved_cover_columns import (
    EXIT_OK,
    EXIT_VERIFY_FAILED,
    run_modes,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres

_PREFIX = "saved cover columns:"
_BOTH = argparse.Namespace(apply=True, verify=True)
_VERIFY = argparse.Namespace(apply=False, verify=True)
_NAMES = "business_profile_key, hidden_at"
_ASSETS = (
    "CREATE TABLE carousel_creator_assets (id VARCHAR(36), role VARCHAR(16))",
    "INSERT INTO carousel_creator_assets VALUES"
    " ('personal', 'cover'), ('company', 'cover'), ('orphan', 'cover'),"
    " ('photo', 'hook')",
)
_GENERATIONS = (
    "CREATE TABLE carousel_projects (id VARCHAR(36), business_profile_key VARCHAR(40))",
    "INSERT INTO carousel_projects VALUES ('p1', NULL), ('p2', 'acme')",
    "CREATE TABLE carousel_cover_generations"
    " (project_id VARCHAR(36), result_asset_id VARCHAR(36))",
    "INSERT INTO carousel_cover_generations VALUES"
    " ('p1', 'personal'), ('p2', 'company'), (NULL, 'orphan'), ('p2', 'photo')",
)
_ROWS_SQL = text(
    "SELECT id, role, business_profile_key, hidden_at"
    " FROM carousel_creator_assets ORDER BY id"
)


@asynccontextmanager
async def _stored_covers(statements: Sequence[str]) -> AsyncIterator[AsyncEngine]:
    async with isolated_schema([]) as engine:
        async with engine.begin() as conn:
            for statement in statements:
                await conn.execute(text(statement))
        yield engine


def _report_lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    lines = capsys.readouterr().out.splitlines()
    return [line for line in lines if line.startswith(_PREFIX)]


# Scenario: The deploy adds the columns once
@requires_postgres
async def test_a_second_run_changes_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async with _stored_covers((*_ASSETS, *_GENERATIONS)) as engine:
        first = await run_modes(engine, _BOTH)
        first_lines = _report_lines(capsys)
        second = await run_modes(engine, _BOTH)
        second_lines = _report_lines(capsys)
        async with engine.connect() as conn:
            rows = [tuple(row) for row in await conn.execute(_ROWS_SQL)]

    assert (first, second) == (EXIT_OK, EXIT_OK)
    assert first_lines == [
        f"{_PREFIX} added {_NAMES}; 1 covers took a company",
        f"{_PREFIX} missing none",
    ]
    assert second_lines == [
        f"{_PREFIX} added none; 0 covers took a company",
        f"{_PREFIX} missing none",
    ]
    assert rows == [
        ("company", "cover", "acme", None),
        ("orphan", "cover", None, None),
        ("personal", "cover", None, None),
        ("photo", "hook", None, None),
    ]


# Scenario: The deploy adds the columns once
@requires_postgres
async def test_the_columns_are_added_before_any_generation_table() -> None:
    async with _stored_covers(_ASSETS) as engine:
        assert await run_modes(engine, _BOTH) == EXIT_OK


# Scenario: The deploy adds the columns once
@requires_postgres
async def test_verify_names_the_missing_columns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async with _stored_covers(_ASSETS) as engine:
        code = await run_modes(engine, _VERIFY)
    assert code == EXIT_VERIFY_FAILED
    assert f"missing {_NAMES}" in capsys.readouterr().out


# Scenario: The deploy adds the columns once
@requires_postgres
async def test_a_database_without_the_table_is_left_alone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    async with isolated_schema([]) as engine:
        code = await run_modes(engine, _BOTH)
    assert code == EXIT_OK
    assert capsys.readouterr().out.count("nothing to do") == 2
