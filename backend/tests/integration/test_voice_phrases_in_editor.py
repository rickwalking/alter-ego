"""The editor names a phrase of the voice that the English text keeps.

Gherkin: tests/features/voice_phrases_translated_ae0798.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration


async def _give_voice(page: Page) -> None:
    async with get_session_maker()() as session:
        persona = PersonaProfileModel(name="Voz", preferred_phrases=["minha querida"])
        session.add(persona)
        await session.flush()
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        project.persona_id = persona.id
        await session.commit()


async def _named(page: Page, english: str) -> list[tuple[object, ...]]:
    saved = await page.put({"index": 2, "texts": {"en": {"heading": english}}})
    assert saved.status_code == 200, saved.text
    await page.load()
    return [
        (each["slide_index"], each["locale"], each["field"], each["message"])
        for each in cast(list[Json], page.seen["issues"])
        if each["code"] == "phrase_not_translated" and each["blocking"] is False
    ]


# Scenario: Named in the editor
async def test_a_personal_carousel_uses_its_persona(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    text = "Minha querida, stir it"
    assert await _named(page, text) == []
    await _give_voice(page)
    said = "Left in Portuguese: minha querida"
    assert await _named(page, text) == [(2, "en", "heading", said)]
    approved = await page.put({"index": 2, "approved": True})
    assert approved.status_code == 200, approved.text
    assert await _named(page, "My dear, stir it") == []


# Scenario: Named in the editor
async def test_a_company_uses_the_voice_of_its_profile(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    await _give_voice(page)
    said = "Left in Portuguese: em regra"
    assert await _named(page, "Em regra, minha querida") == [(2, "en", "heading", said)]
