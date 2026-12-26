"""Two people save the same slides at the same moment on Postgres.

Gherkin: tests/features/slide_editor_ae0710.feature
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.modules.slide_editor.application.drafts import DraftWrite
from rag_backend.modules.slide_editor.domain.models import SlideWork
from rag_backend.modules.slide_editor.infrastructure.draft_rows import SqlDraftRows
from tests.integration.pg_schema_support import isolated_schema, requires_postgres

pytestmark = [pytest.mark.integration, requires_postgres]
_TABLES = (
    "users",
    "persona_profiles",
    "quality_rubrics",
    "carousel_creator_assets",
    "carousel_projects",
    "carousel_slide_drafts",
)


async def _save(engine: AsyncEngine, project_id: str, revision: int) -> bool:
    """One person's save, slow enough for the other to start."""
    draft = DraftWrite("own", (SlideWork(1, {"pt": {"heading": "a"}}),), "")
    async with async_sessionmaker(engine, class_=AsyncSession)() as session:
        await session.execute(text("SET session_replication_role = replica"))
        rows = SqlDraftRows(session, project_id, lambda: datetime.now(UTC))
        wrote = await rows.write(revision, draft)
        await asyncio.sleep(0.05)
        await session.commit()
        return wrote


# Scenario: Someone else saved first
@pytest.mark.parametrize("earlier", [0, 1])
async def test_only_one_of_two_saves_is_kept(earlier: int) -> None:
    async with isolated_schema(_TABLES) as engine:
        project_id = str(uuid4())
        for revision in range(earlier):
            assert await _save(engine, project_id, revision)
        wrote = await asyncio.gather(
            *(_save(engine, project_id, earlier) for _person in range(2))
        )
        assert sorted(wrote) == [False, True]
        async with async_sessionmaker(engine, class_=AsyncSession)() as session:
            rows = SqlDraftRows(session, project_id, lambda: datetime.now(UTC))
            draft = await rows.read()
            assert draft is not None
            assert draft.token.revision == earlier + 1
