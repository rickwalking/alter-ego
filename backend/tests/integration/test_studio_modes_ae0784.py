"""The modes of each studio, stored through the real app.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from tests.support.insurance_deployment import INSURANCE_KEY

_URL = "/api/carousels"
_BODY = {"topic": "Como nasceu o relógio", "audience": "Curiosos", "niche": "História"}
_CHOICES = {
    "theme": "cybersecurity",
    "image_model": "openai",
    "image_style": "cinematic",
}

pytestmark = pytest.mark.integration


@pytest.fixture
def company(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Turn the app into a company deployment."""
    monkeypatch.setenv("BUSINESS_PROFILE_KEY", INSURANCE_KEY)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _persona() -> str:
    row = PersonaProfileModel(
        id=str(uuid4()), name="Lia", writing_samples=[], tone_attributes={}
    )
    async with get_session_maker()() as session:
        session.add(row)
        await session.commit()
    return str(row.id)


async def _stored(project_id: str) -> CarouselProjectModel:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, project_id)
    assert row is not None
    return row


# Scenario: The personal studio stores each added mode with its choices
@pytest.mark.parametrize(
    ("mode", "contract"),
    [
        ("educational", "educational_v2"),
        ("story", "story_v1"),
        ("curiosities", "curiosities_v1"),
    ],
)
async def test_the_personal_studio_stores_the_mode_and_its_choices(
    client: AsyncClient, mode: str, contract: str
) -> None:
    persona_id = await _persona()
    body = {**_BODY, **_CHOICES, "content_mode": mode, "persona_id": persona_id}
    response = await client.post(_URL, json=body)
    assert response.status_code == 201, response.text
    row = await _stored(str(response.json()["id"]))
    assert (row.content_mode, row.presentation_policy_version) == (mode, contract)
    assert row.slide_count == 8
    assert str(row.persona_id) == persona_id
    assert {name: getattr(row, name) for name in _CHOICES} == _CHOICES


# Scenario: A company is not offered a story
async def test_a_company_is_not_offered_a_story(
    client: AsyncClient, company: None
) -> None:
    response = await client.post(_URL, json={**_BODY, "content_mode": "story"})
    assert response.status_code == 422, response.text
    assert response.json()["code"] == "content_mode_not_offered_by_profile"
    async with get_session_maker()() as session:
        count = await session.scalar(
            select(func.count()).select_from(CarouselProjectModel)
        )
    assert count == 0


# Scenario: A company offers curiosities
async def test_a_company_offers_curiosities(client: AsyncClient, company: None) -> None:
    response = await client.post(_URL, json={**_BODY, "content_mode": "curiosities"})
    assert response.status_code == 201, response.text
    row = await _stored(str(response.json()["id"]))
    assert row.presentation_policy_version == "curiosities_v1"
    profile = row.business_profile_snapshot["profile"]
    assert profile["visual"]["template"] == "etiqueta"
    assert profile["editorial"]["prompt_pack"] == "business/v6"
