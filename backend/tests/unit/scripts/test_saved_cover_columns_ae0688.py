"""The saved-cover columns one-shot outside Postgres, and its match with the model.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

import argparse

import pytest
from sqlalchemy import DateTime, String
from sqlalchemy.ext.asyncio import create_async_engine

from rag_backend.infrastructure.database import saved_cover_columns as columns
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCreatorAssetModel,
)
from rag_backend.scripts import saved_cover_columns as cli
from rag_backend.scripts.cli_support import EXIT_USAGE


# Scenario: The deploy adds the columns once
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


# Scenario: The deploy adds the columns once
def test_the_one_shot_adds_exactly_the_columns_the_model_maps() -> None:
    table = CarouselCreatorAssetModel.__table__
    assert table.name == columns.ASSETS_TABLE
    assert CarouselCoverGenerationModel.__tablename__ == columns.GENERATIONS_TABLE
    company = table.columns[columns.COMPANY_COLUMN]
    hidden = table.columns[columns.HIDDEN_COLUMN]
    assert isinstance(company.type, String)
    ddl = columns.COLUMN_DDL[columns.COMPANY_COLUMN]
    assert ddl == f"VARCHAR({company.type.length}) NULL"
    assert isinstance(hidden.type, DateTime)
    assert hidden.type.timezone
    assert company.nullable and hidden.nullable


# Scenario: The deploy adds the columns once
def test_cli_without_a_mode_is_a_usage_error() -> None:
    assert cli.main([]) == EXIT_USAGE
