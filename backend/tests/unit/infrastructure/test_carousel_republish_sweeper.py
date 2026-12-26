"""Unit tests for the server-guaranteed republish sweeper.

Gherkin: tests/features/carousel_text_edit_no_regen.feature,
tests/features/business_profile_snapshot.feature and
tests/features/republish_goes_on_ae0716.feature

The sweep republishes any completed carousel whose ``needs_republish_since``
marker is older than the configured window and clears the marker on success —
the guarantee behind a client that never called republish. The heavy finalize
pipeline is stubbed; the sweep's selection + marker lifecycle is the unit.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.application.services.carousel import carousel_republish
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_BUILD_IN_PROGRESS,
)
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.infrastructure.database import carousel_republish_sweeper
from rag_backend.infrastructure.database.carousel_republish_sweeper import (
    CarouselRepublishSweeperConfig,
    CarouselRepublishSweeperRepository,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel


def _factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def _cleanup_rows(test_engine: AsyncEngine) -> AsyncIterator[None]:
    yield
    async with _factory(test_engine)() as db:
        await db.execute(delete(CarouselProjectModel))
        await db.commit()


async def _add_project(
    db: AsyncSession,
    *,
    marker_age_seconds: int | None,
    status: str = "completed",
) -> str:
    marker = (
        None
        if marker_age_seconds is None
        else datetime.now(UTC) - timedelta(seconds=marker_age_seconds)
    )
    project = CarouselProjectModel(
        id=str(uuid.uuid4()),
        topic="Sweep",
        audience="Devs",
        niche="Tech",
        status=status,
        needs_republish_since=marker,
    )
    db.add(project)
    await db.commit()
    return str(project.id)


def _sweeper(min_age: int = 60) -> CarouselRepublishSweeperRepository:
    return CarouselRepublishSweeperRepository(
        CarouselRepublishSweeperConfig(min_age_seconds=min_age)
    )


async def _marker(db: AsyncSession, project_id: str) -> datetime | None:
    return await db.scalar(
        select(CarouselProjectModel.needs_republish_since).where(
            CarouselProjectModel.id == project_id
        )
    )


@pytest.mark.asyncio
class TestRepublishSweeper:
    async def test_overdue_marker_is_republished_and_cleared(
        self, test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[str] = []

        async def _fake_republish(_db: AsyncSession, project_id: str) -> object:
            calls.append(project_id)
            return SimpleNamespace(completed=True, errors=())

        monkeypatch.setattr(
            carousel_republish, "republish_completed_carousel", _fake_republish
        )
        async with _factory(test_engine)() as db:
            pid = await _add_project(db, marker_age_seconds=600)
            count = await _sweeper().sweep(db)
            assert count == 1
            assert calls == [pid]
            assert await _marker(db, pid) is None

    async def test_fresh_marker_is_not_swept(
        self, test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        async def _fake_republish(_db: AsyncSession, _pid: str) -> object:
            raise AssertionError("fresh marker must not be republished")

        monkeypatch.setattr(
            carousel_republish, "republish_completed_carousel", _fake_republish
        )
        async with _factory(test_engine)() as db:
            pid = await _add_project(db, marker_age_seconds=5)
            count = await _sweeper(min_age=180).sweep(db)
            assert count == 0
            assert await _marker(db, pid) is not None

    async def test_build_conflict_is_swallowed_and_marker_kept(
        self, test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A concurrent client republish holds the lock, so the sweeper retries next tick."""

        asked: list[str] = []

        async def _fake_republish(_db: AsyncSession, _pid: str) -> object:
            asked.append(_pid)
            raise CarouselConflictError(
                CarouselConflict.for_code(CONFLICT_CODE_BUILD_IN_PROGRESS)
            )

        monkeypatch.setattr(
            carousel_republish, "republish_completed_carousel", _fake_republish
        )
        async with _factory(test_engine)() as db:
            pid = await _add_project(db, marker_age_seconds=600)
            sweeper = _sweeper()
            assert await sweeper.sweep(db) == 0
            assert await sweeper.sweep(db) == 0
            assert asked == [pid, pid]
            assert await _marker(db, pid) is not None


# Scenario: A refused carousel does not hold up the ones behind it
@pytest.mark.asyncio
async def test_a_foreign_carousel_is_skipped_and_the_next_one_republished(
    test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with _factory(test_engine)() as db:
        foreign = await _add_project(db, marker_age_seconds=900)
        row = await db.get(CarouselProjectModel, foreign)
        assert row is not None
        row.business_profile_key = "seguros-de-vida"
        await db.commit()
        served = await _add_project(db, marker_age_seconds=600)
        rendered: list[str] = []

        async def _republish(_db: AsyncSession, project_id: str) -> SimpleNamespace:
            rendered.append(project_id)
            return SimpleNamespace(completed=True, errors=())

        monkeypatch.setattr(
            carousel_republish, "republish_completed_carousel", _republish
        )
        sweeper = _sweeper()
        assert await sweeper.sweep(db) == 1
        assert await sweeper.sweep(db) == 0
        assert rendered == [served]
        assert await _marker(db, foreign) is not None


# Scenario: Files that cannot be made do not stop the next carousel
# Scenario: A failed carousel is tried again
@pytest.mark.asyncio
@pytest.mark.parametrize("raised", [True, False])
async def test_failed_files_stop_no_other_carousel(
    test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, raised: bool
) -> None:
    asked: list[str] = []
    async with _factory(test_engine)() as db:
        ids = [await _add_project(db, marker_age_seconds=600) for _ in range(3)]

        async def _republish(session: AsyncSession, project_id: str) -> SimpleNamespace:
            asked.append(project_id)
            if project_id == broken and not raised:
                return SimpleNamespace(completed=False, errors=("render_failed",))
            if project_id == broken:
                await session.execute(delete(CarouselProjectModel))
                raise RuntimeError("text does not fit")
            return SimpleNamespace(completed=True, errors=())

        monkeypatch.setattr(
            carousel_republish, "republish_completed_carousel", _republish
        )
        order = [
            str(row.id)
            for row in await CarouselRepublishSweeperRepository._overdue_rows(db)
        ]
        broken = order[1]
        sweeper = _sweeper()

        assert await sweeper.sweep(db) == 2
        assert asked == order
        waiting = {each for each in ids if await _marker(db, each) is not None}
        assert waiting == {broken}

        assert await sweeper.sweep(db) == 0
        assert asked == order

        row = await db.get(CarouselProjectModel, broken, populate_existing=True)
        assert row is not None
        row.lock_version = int(row.lock_version or 1) + 1
        await db.commit()
        await sweeper.sweep(db)
        await sweeper.sweep(db)
        assert asked == [*order, broken]

        monkeypatch.setattr(carousel_republish_sweeper, "REPUBLISH_RETRY_SECONDS", 0)
        later = _sweeper()
        await later.sweep(db)
        await later.sweep(db)
        assert asked == [*order, broken, broken, broken]
