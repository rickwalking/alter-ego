"""Storing the insurance persona and rubric, and using them on new carousels.

Gherkin: tests/features/profile_starter_kit.feature
"""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.routes.carousels.create_persona import create_persona_id
from rag_backend.api.schemas import CarouselProjectCreate
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
    QualityRubricModel,
)
from rag_backend.modules.business_profile import (
    BusinessProfileError,
    seed_starter_kit,
)
from rag_backend.modules.editorial.public import CarouselRubricAcl
from tests.support.insurance_deployment import serve_insurance

_PERSONA = "Seguros de Vida"
_CREATED = "created"
_UNCHANGED = "unchanged"


def _values(rows: Sequence[object]) -> list[dict[str, object]]:
    return [
        {column.name: getattr(row, column.name) for column in row.__table__.columns}
        for row in rows
    ]


async def _stored(session: AsyncSession) -> list[dict[str, object]]:
    session.expire_all()
    personas = (await session.scalars(select(PersonaProfileModel))).all()
    rubrics = (await session.scalars(select(QualityRubricModel))).all()
    return _values([*personas, *rubrics])


async def _persona(session: AsyncSession, name: str) -> PersonaProfileModel:
    found = await session.scalar(
        select(PersonaProfileModel).where(PersonaProfileModel.name == name)
    )
    assert found is not None
    return found


async def _add_pedro(session: AsyncSession) -> None:
    session.add(PersonaProfileModel(name="Pedro", writing_samples=["Minha voz."]))
    await session.flush()


def _request(**fields: object) -> CarouselProjectCreate:
    return CarouselProjectCreate(
        topic="Quem recebe o seguro", audience="Adultos", niche="Seguros", **fields
    )


@pytest.fixture
def insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


# Scenario: Seed twice
async def test_the_second_seed_changes_nothing(
    db_session: AsyncSession, insurance: None
) -> None:
    first = await seed_starter_kit(db_session)
    assert (first.persona, first.rubric) == (_CREATED, _CREATED)
    before = await _stored(db_session)
    second = await seed_starter_kit(db_session)
    assert (second.persona, second.rubric) == (_UNCHANGED, _UNCHANGED)
    assert await _stored(db_session) == before
    assert len(before) == 2


# Scenario: The personal persona is safe
async def test_the_personal_persona_is_not_touched(
    db_session: AsyncSession, insurance: None
) -> None:
    await _add_pedro(db_session)
    before = _values([await _persona(db_session, "Pedro")])
    await seed_starter_kit(db_session)
    db_session.expire_all()
    assert _values([await _persona(db_session, "Pedro")]) == before


# Scenario: An edit made in the studio survives
async def test_an_edited_persona_is_kept(
    db_session: AsyncSession, insurance: None
) -> None:
    await seed_starter_kit(db_session)
    (await _persona(db_session, _PERSONA)).paragraph_style = "Uma frase."
    await db_session.flush()
    report = await seed_starter_kit(db_session)
    assert "differs" in report.persona
    assert (await _persona(db_session, _PERSONA)).paragraph_style == "Uma frase."


async def test_the_seeded_rubric_scores_new_carousels(
    db_session: AsyncSession, insurance: None
) -> None:
    report = await seed_starter_kit(db_session)
    rubric = await db_session.scalar(select(QualityRubricModel))
    assert report.rubric_is_default
    assert rubric is not None
    chosen = await CarouselRubricAcl(db_session).rubric_for_create(None)
    assert chosen == rubric.id
    assert "source_support" in {each["id"] for each in rubric.criteria}


async def test_a_default_rubric_somebody_chose_stays_the_default(
    db_session: AsyncSession, insurance: None
) -> None:
    db_session.add(QualityRubricModel(name="Outra", criteria=[], is_default=True))
    await db_session.flush()
    assert not (await seed_starter_kit(db_session)).rubric_is_default
    assert not (await seed_starter_kit(db_session)).rubric_is_default


async def test_a_default_for_blog_posts_does_not_count(
    db_session: AsyncSession, insurance: None
) -> None:
    blog = QualityRubricModel(
        name="Blog",
        criteria=[],
        is_default=True,
        applicable_content_types=["blog_post"],
    )
    db_session.add(blog)
    await db_session.flush()
    assert (await seed_starter_kit(db_session)).rubric_is_default


async def test_the_personal_profile_has_nothing_to_seed(
    db_session: AsyncSession,
) -> None:
    with pytest.raises(BusinessProfileError, match="starter kit"):
        await seed_starter_kit(db_session)
    assert await _stored(db_session) == []


# Scenario: A company carousel without a chosen persona
async def test_a_company_carousel_gets_the_company_persona(
    db_session: AsyncSession, insurance: None
) -> None:
    assert await create_persona_id(db_session, _request()) is None
    await seed_starter_kit(db_session)
    stored = (await _persona(db_session, _PERSONA)).id
    assert await create_persona_id(db_session, _request()) == stored
    assert await create_persona_id(db_session, _request(persona_id=stored)) == stored
    assert await create_persona_id(db_session, _request(persona_id=None)) is None


# Scenario: A personal carousel without a chosen persona
async def test_a_personal_carousel_stores_no_persona(db_session: AsyncSession) -> None:
    await _add_pedro(db_session)
    assert await create_persona_id(db_session, _request()) is None
