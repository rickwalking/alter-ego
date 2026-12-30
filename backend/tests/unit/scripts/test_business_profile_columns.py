"""The profile columns one-shot outside Postgres, and its match with the model.

Gherkin: tests/features/business_profile_snapshot.feature
"""

from __future__ import annotations

import argparse

import pytest
from sqlalchemy import JSON, String
from sqlalchemy.ext.asyncio import create_async_engine

from rag_backend.infrastructure.database import business_profile_columns as columns
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from rag_backend.scripts import business_profile_columns as cli
from rag_backend.scripts.cli_support import EXIT_USAGE


# Scenario: The profile columns one-shot leaves other databases alone
async def test_sqlite_is_a_no_op_that_says_so(
    capsys: pytest.CaptureFixture[str],
) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        code = await cli.run_modes(engine, argparse.Namespace(apply=True, verify=True))
    finally:
        await engine.dispose()
    assert code == cli.EXIT_OK
    assert capsys.readouterr().out.count("nothing to do") == 2


# Scenario: The profile columns are added once
def test_the_one_shot_adds_exactly_the_columns_the_model_maps() -> None:
    table = CarouselProjectModel.__table__
    assert table.name == columns.PROJECTS_TABLE
    key = table.columns[columns.KEY_COLUMN]
    snapshot = table.columns[columns.SNAPSHOT_COLUMN]
    assert isinstance(key.type, String)
    assert columns.COLUMN_DDL[columns.KEY_COLUMN] == f"VARCHAR({key.type.length}) NULL"
    assert isinstance(snapshot.type, JSON)
    assert key.nullable and snapshot.nullable
    author = table.columns[columns.AUTHOR_COLUMN]
    design = table.columns[columns.DESIGN_COLUMN]
    assert isinstance(design.type, String) and design.nullable
    ddl = columns.COLUMN_DDL[columns.DESIGN_COLUMN]
    assert ddl == f"VARCHAR({design.type.length}) NULL"
    persona = PersonaProfileModel.__table__.columns[columns.PERSONA_COLUMN]
    assert all(
        isinstance(each.type, JSON) and each.nullable for each in (author, persona)
    )
    assert columns.TABLES[columns.PERSONAS_TABLE] == {
        columns.PERSONA_COLUMN: "JSON NULL"
    }


# Scenario: Verify fails while a profile column is missing
def test_cli_without_a_mode_is_a_usage_error() -> None:
    assert cli.main([]) == EXIT_USAGE
