"""Varied automatic covers through the real stack, on Postgres.

Feature: Varied automatic covers
(tests/features/autopilot_varied_covers_ae0689.feature). Only the chat model,
the image bridge and the scheduling of the background task are stubbed. Skipped
without a Postgres ``DATABASE_URL`` (CI sets one).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from uuid import UUID

import pytest
import pytest_asyncio
from sqlalchemy import update

from rag_backend.agents.cover_generation_prompts import (
    cover_edit_prompt,
    cover_scene_edit_prompt,
)
from rag_backend.application.services.carousel.cover_generation import prompt_digest
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCoverSceneModel,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autostart import (
    schedule_autopilot_cover,
)
from rag_backend.modules.editorial.infrastructure.cover_history import CoverHistory
from tests.integration.pg_schema_support import requires_postgres
from tests.integration.varied_covers_pg_support import (
    IDEAS,
    TOPIC,
    CoverStack,
    cover_stack,
)

pytestmark = requires_postgres


@pytest_asyncio.fixture(loop_scope="function")
async def stack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[CoverStack]:
    async with cover_stack(tmp_path, monkeypatch) as made:
        yield made


async def test_nine_photos_take_three_covers(stack: CoverStack) -> None:
    """Scenario: Every photo gets its turn."""
    owner = await stack.owner(photos=9)

    used = []
    for _ in range(4):
        row = await stack.run(await stack.carousel(owner))
        used.append(row.photo_ids)

    first_turn = [photo for cover in used[:3] for photo in cover]
    assert len(first_turn) == len(set(first_turn)) == 9
    assert set(used[3]) == set(used[0])


async def test_two_starts_at_once_take_different_photos(stack: CoverStack) -> None:
    """Scenario: Two carousels starting together do not share photos."""
    owner = await stack.owner(photos=9)
    carousels = [await stack.carousel(owner) for _ in range(3)]

    ids = await asyncio.gather(*(stack.start(project) for project in carousels))

    used = [photo for found in ids for photo in (await stack.row(found)).photo_ids]
    assert len(used) == len(set(used)) == 9


async def test_the_next_cover_gets_another_scene(stack: CoverStack) -> None:
    """Scenario: A different scene."""
    owner = await stack.owner(photos=3)

    first = await stack.run(await stack.carousel(owner))
    second = await stack.run(await stack.carousel(owner))

    sent = [job.prompt for job in stack.editor.jobs]
    assert len(sent) == 2
    for idea, prompt in zip(IDEAS, sent, strict=False):
        assert f"Clothes: {idea['wardrobe']}" in prompt
        assert f"Pose: {idea['pose']}" in prompt
        assert f"Place: {idea['location']}" in prompt
        assert f"Light: {idea['light']}" in prompt
    assert f"- clothes: {IDEAS[0]['wardrobe']}" in stack.prompts[1]
    assert (first.status, second.status) == ("succeeded", "succeeded")


async def test_the_scene_is_kept_with_the_generation(stack: CoverStack) -> None:
    """Scenario: The scene is kept for the next covers."""
    project = await stack.carousel(await stack.owner(photos=1))

    row = await stack.run(project)

    (scene,) = await stack.latest(project)
    assert scene.wardrobe == IDEAS[0]["wardrobe"]
    assert row.prompt_sha256 == prompt_digest(scene.direction())
    assert stack.editor.jobs[0].prompt == cover_scene_edit_prompt(scene.direction())


async def test_other_owners_and_companies_do_not_count(stack: CoverStack) -> None:
    """Scenario: Another owner's covers do not count.

    Also Scenario: Another company's covers do not count.
    """
    owner, other = await stack.owner(photos=3), await stack.owner(photos=3)
    stranger = await stack.run(await stack.carousel(other))
    moved = await stack.carousel(owner)
    await stack.run(moved)
    await stack.move(moved, "another-company")
    default = await stack.run(await stack.carousel(owner, company="pedro"))
    project = await stack.carousel(owner)

    async with stack.sessions() as session:
        uses = await CoverHistory(session).photo_uses(owner)
        kept = await session.get(CarouselCoverSceneModel, default.id)
    latest = await stack.latest(project)

    assert set(uses).isdisjoint(UUID(photo) for photo in stranger.photo_ids)
    assert kept is not None
    assert latest == (kept.to_entity(),)


async def test_a_company_carousel_never_takes_the_owners_photos(
    stack: CoverStack,
) -> None:
    """Scenario: A company's carousel gets no automatic cover."""
    project = await stack.carousel(
        await stack.owner(photos=3), company="another-company"
    )

    async with stack.sessions() as session:
        outcome = await schedule_autopilot_cover(session, project)

    assert (outcome.scheduled, outcome.reason) == (False, "other_company")
    assert stack.tasks == []


async def test_a_failed_cover_is_not_avoided(stack: CoverStack) -> None:
    """Scenario: A failed cover's scene is not avoided."""
    project = await stack.carousel(await stack.owner(photos=1))
    row = await stack.run(project)
    async with stack.sessions() as session:
        await session.execute(
            update(CarouselCoverGenerationModel)
            .where(CarouselCoverGenerationModel.id == row.id)
            .values(status="failed")
        )
        await session.commit()

    assert await stack.latest(project) == ()


def _broken(_prompt: str) -> str:
    raise RuntimeError("down")


@pytest.mark.parametrize("answer", [_broken, lambda _prompt: "no scene here"])
async def test_without_a_scene_the_title_is_used(
    stack: CoverStack, answer: Callable[[str], str]
) -> None:
    """Scenario: The scene cannot be written."""
    stack.answer = answer

    row = await stack.run(await stack.carousel(await stack.owner(photos=1)))

    assert row.status == "succeeded"
    assert row.prompt_sha256 == prompt_digest(TOPIC)
    assert stack.editor.jobs[0].prompt == cover_edit_prompt(TOPIC)
    assert await stack.scenes() == 0


async def test_only_other_clothes_use_the_title(stack: CoverStack) -> None:
    """Scenario: No idea has usual clothes.

    Feature: tests/features/cover_clothes_ae0696.feature.
    """
    dressed = {**IDEAS[0], "wardrobe": "vestido de linho", "prompt": "Vestido de linho"}
    stack.answer = lambda _prompt: json.dumps({"ideas": [dressed, dressed]})

    row = await stack.run(await stack.carousel(await stack.owner(photos=1)))

    assert row.status == "succeeded"
    assert len(stack.prompts) == 2
    assert stack.editor.jobs[0].prompt == cover_edit_prompt(TOPIC)
    assert await stack.scenes() == 0


async def test_a_scene_that_cannot_be_stored_is_not_used(
    stack: CoverStack, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: The scene cannot be stored."""

    async def _refuse(_self: object, _generation: object, _scene: object) -> None:
        raise RuntimeError("database down")

    monkeypatch.setattr(CoverHistory, "record_scene", _refuse)

    row = await stack.run(await stack.carousel(await stack.owner(photos=1)))

    assert row.status == "succeeded"
    assert stack.editor.jobs[0].prompt == cover_edit_prompt(TOPIC)


async def test_the_run_never_waits_for_the_scene(stack: CoverStack) -> None:
    """Scenario: The scene cannot be written (the model is asked in the task only)."""
    await stack.start(await stack.carousel(await stack.owner(photos=1)))

    assert stack.prompts == []
    assert len(stack.tasks) == 1
