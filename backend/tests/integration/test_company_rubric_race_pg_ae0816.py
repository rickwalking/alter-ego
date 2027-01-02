"""Two people at one rubric at the same time, on Postgres.

Gherkin: tests/features/company_rubrics_ae0816.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.database.models import (
    CompanyRubricModel,
    QualityRubricModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import company_chosen
from rag_backend.modules.editorial.public import CarouselRubricAcl, RubricChoiceError
from rag_backend.modules.studio_companies.domain.errors import RubricUnknownError
from rag_backend.modules.studio_companies.rubrics import (
    WantedCriterion,
    WantedRubric,
    add_rubric,
    change_rubric,
    remove_rubric,
)
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.support.served_companies import TEST_COMPANY, serve_companies

pytestmark = [pytest.mark.integration, requires_postgres]

_A_WHILE = 0.3
_WANTED = WantedRubric(
    "Nossa", None, (WantedCriterion("Clareza", "Uma ideia", "", 1.0, 0.7),)
)
Sessions = async_sessionmaker[AsyncSession]


@pytest_asyncio.fixture(loop_scope="function")
async def sessions(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Sessions]:
    serve_companies(monkeypatch)
    tables = [
        "users",
        "persona_profiles",
        "carousel_creator_assets",
        "quality_rubrics",
        "company_rubrics",
        "carousel_projects",
        "rubric_evaluation_scores",
    ]
    async with isolated_schema(tables) as engine:
        yield async_sessionmaker(engine, expire_on_commit=False)


async def _made(sessions: Sessions) -> UUID:
    async with sessions() as session, session.begin():
        return UUID(str((await add_rubric(session, TEST_COMPANY, _WANTED)).id))


async def _remove(sessions: Sessions, rubric_id: UUID) -> None:
    async with sessions() as session, session.begin():
        await remove_rubric(session, TEST_COMPANY, rubric_id)


async def _change(sessions: Sessions, rubric_id: UUID) -> None:
    async with sessions() as session, session.begin():
        await change_rubric(session, TEST_COMPANY, (rubric_id, _WANTED))


async def _chosen(session: AsyncSession, rubric_id: UUID) -> str | None:
    with company_chosen(TEST_COMPANY):
        return await CarouselRubricAcl(session).rubric_for_create(str(rubric_id))


def _carousel(rubric_id: str | None) -> CarouselProjectModel:
    return CarouselProjectModel(topic="t", audience="a", niche="n", rubric_id=rubric_id)


# Scenario: Somebody removes a rubric while a carousel is created with it
async def test_a_removal_waits_for_the_carousel(sessions: Sessions) -> None:
    rubric_id = await _made(sessions)
    async with sessions() as creating, creating.begin():
        chosen = await _chosen(creating, rubric_id)
        removal = asyncio.create_task(_remove(sessions, rubric_id))
        await asyncio.sleep(_A_WHILE)
        assert not removal.done()
        creating.add(_carousel(chosen))
    await removal
    async with sessions() as session:
        owner = await session.get(CompanyRubricModel, str(rubric_id))
        assert owner is not None and owner.retired_at is not None
        assert await session.get(QualityRubricModel, str(rubric_id)) is not None
        with pytest.raises(RubricChoiceError):
            await _chosen(session, rubric_id)


async def test_a_carousel_waits_for_the_removal(sessions: Sessions) -> None:
    rubric_id = await _made(sessions)

    async def _create() -> None:
        async with sessions() as session, session.begin():
            session.add(_carousel(await _chosen(session, rubric_id)))

    async with sessions() as removing, removing.begin():
        await remove_rubric(removing, TEST_COMPANY, rubric_id)
        creation = asyncio.create_task(_create())
        await asyncio.sleep(_A_WHILE)
        assert not creation.done()
    with pytest.raises(RubricChoiceError):
        await creation


# Scenario: A rubric is changed while carousels use it
async def test_two_changes_make_one_new_rubric(sessions: Sessions) -> None:
    rubric_id = await _made(sessions)
    async with sessions() as session, session.begin():
        session.add(_carousel(str(rubric_id)))
    outcomes = await asyncio.gather(
        _change(sessions, rubric_id),
        _change(sessions, rubric_id),
        return_exceptions=True,
    )
    assert sorted(type(each) for each in outcomes if each) == [RubricUnknownError]
