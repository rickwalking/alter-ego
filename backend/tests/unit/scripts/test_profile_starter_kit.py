"""The starter kit command, on a real database file.

Gherkin: tests/features/profile_starter_kit.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import Base
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from rag_backend.scripts import profile_starter_kit as script
from tests.support.insurance_deployment import serve_insurance

pytestmark = pytest.mark.unit


@pytest.fixture
async def database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AsyncEngine]:
    """The database ``DATABASE_URL`` names, with its tables."""
    url = f"sqlite+aiosqlite:///{tmp_path / 'app.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    engine = create_async_engine(url)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()
    monkeypatch.undo()
    get_settings.cache_clear()


async def _personas(engine: AsyncEngine) -> int:
    async with engine.connect() as connection:
        count = select(func.count()).select_from(PersonaProfileModel)
        return int(await connection.scalar(count) or 0)


async def test_review_prints_only_the_text_on_stdout(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    serve_insurance(monkeypatch)
    assert await script.main(["review"]) == 0
    printed = capsys.readouterr()
    assert printed.out.startswith("# Seguros de Vida: texto para aprovação")
    assert "sha256:" not in printed.out
    assert "approval: missing" in printed.err
    assert "review_hash: sha256:" in printed.err


# Scenario: Seed twice
async def test_seed_is_stored_and_a_second_run_changes_nothing(
    database: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    serve_insurance(monkeypatch)
    assert await script.main(["seed"]) == 0
    assert capsys.readouterr().out == "persona: created\nrubric: created\n"
    assert await _personas(database) == 1
    assert await script.main(["seed"]) == 0
    assert capsys.readouterr().out == "persona: unchanged\nrubric: unchanged\n"
    assert await _personas(database) == 1


@pytest.mark.parametrize("command", ["review", "seed"])
async def test_a_profile_without_a_kit_is_refused(
    database: AsyncEngine, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    assert await script.main([command]) == 1
    assert "no starter kit" in capsys.readouterr().err
    assert await _personas(database) == 0
