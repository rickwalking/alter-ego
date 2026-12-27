"""The board names the step a run is making. Gherkin: slides_step_ae0742.feature."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio

from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.integration.carousel_copy_support import CopyEnv, copy_env_context


@pytest_asyncio.fixture
async def env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[CopyEnv]:
    from rag_backend.api.middleware.rate_limiting import limiter

    limiter.reset()
    async with copy_env_context(tmp_path, monkeypatch) as built:
        yield built


async def _run(project_id: str, status: str, action: str | None) -> None:
    from rag_backend.infrastructure.database.config import get_session_maker

    now = datetime.now(UTC)
    async with get_session_maker()() as session:
        session.add(
            GenerationRunModel(
                id=uuid4(),
                kind="workflow_resume",
                dedupe_key=f"resume:{project_id}:1",
                status=status,
                payload={} if action is None else {"action": action},
                carousel_project_id=project_id,
                attempts=1,
                phase_attempts={},
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()


async def _step_on_board(env: CopyEnv, project_id: str) -> object:
    async with env.client_for(env.owner) as client:
        response = await client.get("/api/workflow-board")
    assert response.status_code == 200
    cards = [card for column in response.json()["columns"] for card in column["cards"]]
    (card,) = [card for card in cards if card["id"] == project_id]
    return card["step_now"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("phase", "status", "action", "step"),
    [
        ("outline", "running", "approve", "content"),
        ("design", "running", "approve", "images"),
        ("images", "running", "revise", "images"),
        ("brief", "running", None, "research"),
        ("design", "running", "revise", None),
        ("outline", "queued", "approve", None),
    ],
)
async def test_card_names_the_step_being_made(
    env: CopyEnv, phase: str, status: str, action: str | None, step: str | None
) -> None:
    """Scenario: The board says which step is being made"""
    project_id = await env.seed_carousel()
    await env.set_project(project_id, {"current_phase": phase})
    assert await _step_on_board(env, project_id) is None
    await _run(project_id, status, action)
    assert await _step_on_board(env, project_id) == step
