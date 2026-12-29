"""Test processes that run side by side share no checkpoint file.

Feature: the application starts in many test processes at once
  Scenario: a started application keeps its checkpoints in memory
  Scenario: the SQLite backend still opens the file it is given
"""

from contextlib import AsyncExitStack
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from rag_backend.agents.harness.checkpointer import build_checkpointer
from rag_backend.infrastructure.config.settings import Settings


# Scenario: a started application keeps its checkpoints in memory
async def test_the_settings_of_the_tests_open_no_file() -> None:
    async with AsyncExitStack() as stack:
        saver = await build_checkpointer(Settings(), stack)

    assert isinstance(saver, InMemorySaver)


# Scenario: the SQLite backend still opens the file it is given
async def test_the_sqlite_backend_opens_its_file(tmp_path: Path) -> None:
    file = tmp_path / "new" / "checkpoints.sqlite"
    settings = Settings(
        carousel_checkpoint_backend="sqlite", carousel_checkpoint_sqlite_path=str(file)
    )

    async with AsyncExitStack() as stack:
        saver = await build_checkpointer(settings, stack)
        assert isinstance(saver, AsyncSqliteSaver)
        await saver.setup()

    assert file.exists()
