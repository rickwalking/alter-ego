"""Two processes take the same post, and two people press, on Postgres.

Gherkin: tests/features/linkedin_ae0753.feature
"""

from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.modules.linkedin.constants import PostLanguage
from rag_backend.modules.linkedin.domain.models import Ask, PostKey
from rag_backend.modules.linkedin.infrastructure.post_rows import SqlPosts
from rag_backend.modules.linkedin.infrastructure.rows import UtcClock
from tests.integration.pg_schema_support import isolated_schema, requires_postgres

pytestmark = [pytest.mark.integration, requires_postgres]
_TABLES = (
    "users",
    "persona_profiles",
    "quality_rubrics",
    "carousel_creator_assets",
    "carousel_projects",
    "linkedin_posts",
)
_SLOW = 0.05


async def _ask(engine: AsyncEngine, key: PostKey) -> bool:
    async with async_sessionmaker(engine, class_=AsyncSession)() as session:
        await session.execute(text("SET session_replication_role = replica"))
        ask = Ask(key=key, company_key="pedro", user_id=str(uuid4()))
        asked = await SqlPosts(session, UtcClock()).ask(ask, UtcClock().now())
        await asyncio.sleep(_SLOW)
        await session.commit()
        return asked


async def _claim(engine: AsyncEngine, key: PostKey) -> bool:
    async with async_sessionmaker(engine, class_=AsyncSession)() as session:
        claimed = await SqlPosts(session, UtcClock()).claim(key)
        await asyncio.sleep(_SLOW)
        await session.commit()
        return claimed is not None


# Scenario: Two senders at the same moment
async def test_one_of_two_senders_takes_the_post() -> None:
    async with isolated_schema(_TABLES) as engine:
        key = PostKey(str(uuid4()), PostLanguage.PT)
        assert all(await asyncio.gather(*(_ask(engine, key) for _press in range(2))))
        taken = await asyncio.gather(*(_claim(engine, key) for _sender in range(3)))
        assert sorted(taken) == [False, False, True]
        assert not await _ask(engine, key)
