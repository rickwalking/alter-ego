"""Several workers and people at one post at the same time, on Postgres.

Gherkin: tests/features/company_instagram_ae0818.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.company_channels.constants import CLAIM_LIFETIME
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    Claim,
    add_publication,
    automatic_row,
    change_publication,
    claim_due,
    held_by,
    publication_of,
    still_open,
)
from rag_backend.modules.company_channels.infrastructure.vault import Slot
from tests.integration.pg_schema_support import isolated_schema, requires_postgres

pytestmark = [pytest.mark.integration, requires_postgres]

_SLOT = Slot("padaria", "instagram")
Sessions = async_sessionmaker[AsyncSession]


@pytest_asyncio.fixture(loop_scope="function")
async def sessions() -> AsyncIterator[Sessions]:
    tables = [
        "users",
        "persona_profiles",
        "carousel_creator_assets",
        "quality_rubrics",
        "carousel_projects",
        "company_publications",
    ]
    async with isolated_schema(tables) as engine:
        yield async_sessionmaker(engine, expire_on_commit=False)


async def _carousel(sessions: Sessions) -> CarouselProjectModel:
    async with sessions() as session, session.begin():
        made = CarouselProjectModel(topic="t", audience="a", niche="n")
        session.add(made)
    return made


async def _claim(sessions: Sessions, now: datetime) -> list[Claim]:
    async with sessions() as session, session.begin():
        return await claim_due(session, now)


async def _add(sessions: Sessions, made: CarouselProjectModel) -> bool:
    async with sessions() as session, session.begin():
        row = automatic_row(made, _SLOT, datetime.now(UTC) - timedelta(minutes=1))
        return await add_publication(session, row)


# Scenario: Two at once
async def test_one_row_and_one_claim(sessions: Sessions) -> None:
    made = await _carousel(sessions)
    assert sum(await asyncio.gather(*(_add(sessions, made) for _ in range(4)))) == 1
    now = datetime.now(UTC)
    taken = await asyncio.gather(
        *(_claim(sessions, now + timedelta(microseconds=one)) for one in range(4))
    )
    assert sum(len(one) for one in taken) == 1


# Scenario: The server stops while it publishes
async def test_only_the_last_claim_writes(sessions: Sessions) -> None:
    made = await _carousel(sessions)
    await _add(sessions, made)
    now = datetime.now(UTC)
    (first,) = await _claim(sessions, now)
    assert await _claim(sessions, now + CLAIM_LIFETIME / 2) == []
    (second,) = await _claim(sessions, now + CLAIM_LIFETIME * 1.1)
    done = {"state": "published"}
    async with sessions() as session, session.begin():
        assert not await change_publication(session, held_by(first), dict(done))
        open_ = still_open(str(made.id), _SLOT)
        assert not await change_publication(session, open_, {"state": "waiting"})
        assert await change_publication(session, held_by(second), dict(done))
        row = await publication_of(session, str(made.id), _SLOT.channel)
        assert row is not None
        assert (row.state, row.attempts) == ("published", 2)
