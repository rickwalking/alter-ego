"""A cover asked for by hand keeps its photos, direction and instruction.

Feature: Varied automatic covers (AE-0689)
(tests/features/autopilot_varied_covers_ae0689.feature). The real app over an
in-memory SQLite database with a fake image bridge editor.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from rag_backend.agents.cover_generation_prompts import cover_edit_prompt
from tests.integration.cover_generation_support import (
    BLUE,
    PROMPT,
    RED,
    generate,
    generation_rows,
    install_fake_editor,
    project,
)
from tests.integration.hook_photo_support import upload_photo


@pytest.fixture(autouse=True)
def _fresh_limiter() -> Iterator[None]:
    from rag_backend.api.middleware.rate_limiting import limiter

    limiter.reset()
    yield
    limiter.reset()


@pytest.mark.integration
async def test_the_chosen_photo_and_direction_go_twice(
    client: AsyncClient, asset_dirs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: A cover asked for by hand does not change."""
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models import CarouselCoverSceneModel

    editor = install_fake_editor(monkeypatch)
    chosen = await upload_photo(client, RED)
    await upload_photo(client, BLUE)
    project_id = await project(client, chosen["id"])

    for _ in range(2):
        await generate(client, project_id, [chosen["id"]])

    rows = await generation_rows(project_id)
    assert [row["photo_ids"] for row in rows] == [[chosen["id"]]] * 2
    assert [job.prompt for job in editor.jobs] == [f"direction: {PROMPT}"] * 2
    assert editor.renderers == [cover_edit_prompt] * 2
    async with get_session_maker()() as session:
        scenes = select(func.count()).select_from(CarouselCoverSceneModel)
        assert await session.scalar(scenes) == 0
