"""The monthly limit and the saved cover through the real stack, on Postgres.

Gherkin: tests/features/saved_covers_follow_ups_ae0702.feature. The refusal, the
library, the project lock and the write are real; only the image service and the
background task are stubbed. Skipped without a Postgres ``DATABASE_URL``.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from rag_backend.domain.constants.creator_asset import build_creator_asset_filename
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.infrastructure.cover_autostart import (
    EditorialAutoCoverScheduler,
)
from rag_backend.modules.editorial.public import (
    carousel_project_lock,
    use_least_used_cover,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.integration.test_autopilot_cover_autostart_pg_ae0581 import (
    _fake_bridge,
    _seed,
    _spend,
    _tables,
)
from tests.integration.test_saved_cover_autopilot_pg_ae0688 import _cover, _generation

pytestmark = [requires_postgres, pytest.mark.usefixtures("asset_dirs")]

_BUSY_SECONDS = 0.3


async def _carousel_with_library(engine: AsyncEngine) -> tuple[str, str, str]:
    """An owner with photos, one saved cover and a new carousel; the three ids."""
    assets = Path(get_settings().carousel_creator_assets_dir)
    assets.mkdir(parents=True, exist_ok=True)
    owner_id, project_id, _ = await _seed(engine, assets)
    cover = _cover(owner_id, "a")
    name = build_creator_asset_filename(str(cover.content_sha256))
    (assets / name).write_bytes(b"x")
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add(cover)
        await session.flush()
        session.add(_generation(owner_id, str(cover.id)))
        await session.commit()
    return owner_id, project_id, str(cover.id)


async def _on_slide_one(engine: AsyncEngine, project_id: str) -> object:
    async with async_sessionmaker(engine)() as session:
        project = await session.get(CarouselProjectModel, project_id)
        assert project is not None
        return (project.slide_cover or {}).get("asset_id")


# Scenario: A real limit refusal puts a saved cover on slide 1
@pytest.mark.parametrize("spent", [(99, "succeeded"), (299, "failed")])
async def test_a_real_refusal_ends_with_the_saved_cover(
    monkeypatch: pytest.MonkeyPatch, spent: tuple[int, str]
) -> None:
    scheduled = _fake_bridge(monkeypatch)
    async with isolated_schema(_tables()) as engine:
        owner_id, project_id, cover_id = await _carousel_with_library(engine)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions() as session:
            await _spend(session, owner_id, *spent)

        await EditorialAutoCoverScheduler(sessions, consent=True).start_cover(
            project_id
        )

        assert await _on_slide_one(engine, project_id) == cover_id
    assert scheduled == []


# Scenario: A carousel that is busy for a moment still gets the saved cover
async def test_a_short_lock_does_not_lose_the_saved_cover() -> None:
    async with isolated_schema(_tables()) as engine:
        _, project_id, cover_id = await _carousel_with_library(engine)
        held = asyncio.Event()

        async def _busy() -> None:
            async with carousel_project_lock(engine, project_id):
                held.set()
                await asyncio.sleep(_BUSY_SECONDS)

        busy = asyncio.create_task(_busy())
        await held.wait()
        taken = await use_least_used_cover(
            async_sessionmaker(engine, expire_on_commit=False), project_id
        )
        await busy

        assert str(taken) == cover_id
        assert await _on_slide_one(engine, project_id) == cover_id
