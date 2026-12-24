"""The preview and the samples of the next automatic covers, on Postgres.

Feature: Varied automatic covers
(tests/features/autopilot_varied_covers_ae0689.feature). Only the chat model,
the image bridge and the scheduling of the background task are stubbed. Skipped
without a Postgres ``DATABASE_URL`` (CI sets one).
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import func, select

from rag_backend.infrastructure.database import config as db_config
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCoverSceneModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import NotInCompanyError
from rag_backend.modules.editorial.infrastructure import (
    cover_preview,
)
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


async def test_the_preview_stores_and_sends_nothing(stack: CoverStack) -> None:
    """Scenario: The choices are previewed without the image service."""
    project = await stack.carousel(await stack.owner(photos=6))

    first, second, third = await cover_preview.preview_covers(
        project, ["Tema um", "Tema dois", "Tema três"]
    )

    assert set(first.photo_ids).isdisjoint(second.photo_ids)
    assert third.photo_ids == first.photo_ids
    assert f"Clothes: {IDEAS[0]['wardrobe']}" in first.text()
    assert f"Clothes: {IDEAS[1]['wardrobe']}" in second.text()
    assert "Tema dois" in second.text()
    assert stack.editor.jobs == []
    assert await stack.scenes() == 0
    async with stack.sessions() as session:
        rows = select(func.count()).select_from(CarouselCoverGenerationModel)
        assert await session.scalar(rows) == 0


async def test_the_preview_works_before_the_table_exists(stack: CoverStack) -> None:
    """Scenario: The choices are previewed without the image service."""
    project = await stack.carousel(await stack.owner(photos=1))
    async with stack.engine.begin() as connection:
        await connection.run_sync(CarouselCoverSceneModel.__table__.drop)
    stack.answer = lambda _prompt: "no scene here"

    (preview,) = await cover_preview.preview_covers(project, [])

    assert preview.direction == TOPIC
    assert "title (no usable scene)" in preview.text()


async def test_samples_are_offered_and_slide_one_stays(stack: CoverStack) -> None:
    """Scenario: Samples are generated for the owner."""
    from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
        EditorialGeneratedCovers,
    )
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        SqlCoverGenerationRepository,
    )

    project = await stack.carousel(await stack.owner(photos=6))
    async with stack.engine.begin() as connection:
        await connection.run_sync(CarouselCoverSceneModel.__table__.drop)

    samples = await cover_preview.generate_samples(project, ["Tema um", "Tema dois"])

    assert all("succeeded" in sample.text() for sample in samples)
    assert [sample.written for sample in samples] == [True, True]
    assert len(stack.editor.jobs) == 2
    async with stack.sessions() as session:
        offered = await EditorialGeneratedCovers(session).covers(project)
        chosen = await SqlCoverGenerationRepository(session).autopilot_selection(
            project
        )
        row = await session.get(CarouselProjectModel, project)
    assert len(offered) == 2
    assert chosen is None
    assert row is not None
    assert row.slide_cover is None


async def test_a_company_carousel_is_refused(stack: CoverStack) -> None:
    """Scenario: A company's carousel gets no automatic cover."""
    project = await stack.carousel(
        await stack.owner(photos=1), company="another-company"
    )

    with pytest.raises(NotInCompanyError):
        await cover_preview.preview_covers(project, [])
    with pytest.raises(NotInCompanyError):
        await cover_preview.generate_samples(project, [])
    assert stack.editor.jobs == []


async def test_an_unknown_carousel_ends_the_preview(stack: CoverStack) -> None:
    """Scenario: The choices are previewed without the image service."""
    with pytest.raises(SystemExit, match="carousel not found"):
        await cover_preview.preview_covers(str(uuid4()), [])


@pytest.mark.parametrize(
    ("flags", "maker"),
    [([], "preview_covers"), (["--generate"], "generate_samples")],
)
async def test_the_command_prints_each_cover(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flags: list[str],
    maker: str,
) -> None:
    """Scenario: The choices are previewed without the image service.

    The command starts its own event loop, so it runs in a thread.
    """
    asked: list[tuple[str, list[str]]] = []

    async def _make(
        project: str, topics: list[str]
    ) -> tuple[cover_preview.CoverPreview, ...]:
        asked.append((project, topics))
        return (
            cover_preview.CoverPreview(
                topic="Tema", photo_ids=(), direction="Tema", written=False
            ),
        )

    async def _close() -> None:
        return None

    monkeypatch.setattr(cover_preview, maker, _make)
    monkeypatch.setattr(db_config, "attach_db", lambda _url: None)
    monkeypatch.setattr(db_config, "close_db", _close)

    command = ["--project", "p-1", "--topic", "Tema", *flags]
    await asyncio.to_thread(cover_preview.main, command)

    assert asked == [("p-1", ["Tema"])]
    assert "Photos: none" in capsys.readouterr().out
