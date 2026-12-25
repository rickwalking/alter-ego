"""Two carousels at the monthly limit, started together, on Postgres.

Gherkin: tests/features/saved_covers_ae0688.feature. The library, the owner's lock
and the conditional write are real. Skipped without a Postgres ``DATABASE_URL``.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.domain.constants.creator_asset import build_creator_asset_filename
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCreatorAssetModel,
    UserModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.editorial.infrastructure.saved_cover_fallback import (
    use_least_used_cover,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.integration.test_autopilot_cover_autostart_pg_ae0581 import _tables


def _cover(owner_id: str, digit: str) -> CarouselCreatorAssetModel:
    digest = digit * 64
    return CarouselCreatorAssetModel(
        id=str(uuid4()),
        owner_id=owner_id,
        content_sha256=digest,
        media_type="image/webp",
        width=1080,
        height=1350,
        relative_path=f"{owner_id}/{digest}.webp",
        role="cover",
    )


def _generation(owner_id: str, asset_id: str) -> CarouselCoverGenerationModel:
    return CarouselCoverGenerationModel(
        id=str(uuid4()),
        project_id=None,
        owner_id=owner_id,
        status=CoverGenerationStatus.SUCCEEDED.value,
        prompt_sha256="0" * 64,
        photo_count=1,
        model="m",
        cost_usd=0.0,
        result_asset_id=asset_id,
        created_at=datetime.now(UTC),
    )


async def _seed(session: AsyncSession, count: int) -> list[str]:
    """An owner with ``count`` saved covers and as many new carousels; their ids."""
    owner_id = str(uuid4())
    session.add(
        UserModel(
            id=owner_id,
            email=f"{owner_id}@pg.test",
            full_name="Owner",
            hashed_password="x",
            role="editor",
        )
    )
    await session.flush()
    covers = [_cover(owner_id, str(index)) for index in range(count)]
    assets = Path(get_settings().carousel_creator_assets_dir)
    assets.mkdir(parents=True, exist_ok=True)
    for cover in covers:
        name = build_creator_asset_filename(str(cover.content_sha256))
        (assets / name).write_bytes(b"x")
    session.add_all(covers)
    await session.flush()
    session.add_all(_generation(owner_id, str(cover.id)) for cover in covers)
    projects = [
        CarouselProjectModel(
            id=str(uuid4()),
            topic="T",
            audience="A",
            niche="N",
            owner_id=owner_id,
            content_mode="pov",
        )
        for _ in range(count)
    ]
    session.add_all(projects)
    await session.commit()
    return [str(project.id) for project in projects]


async def _taken(engine: AsyncEngine, count: int) -> list[object]:
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        projects = await _seed(session, count)
    return list(
        await asyncio.gather(*(use_least_used_cover(sessions, id_) for id_ in projects))
    )


# Scenario: Two carousels started together take different covers
@requires_postgres
@pytest.mark.asyncio
@pytest.mark.usefixtures("asset_dirs")
async def test_carousels_started_together_take_different_covers() -> None:
    async with isolated_schema(_tables()) as engine:
        taken = await _taken(engine, 4)
    assert None not in taken
    assert len(set(taken)) == 4
