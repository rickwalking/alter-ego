"""Choosing a design family over HTTP, and opening it in the editor.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from rag_backend.application.services.carousel_refinement import (
    CarouselRefinementMixin,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_CARTAZ_DE_FEIRA
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.support.company_users import company_user, signed_in
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_BODY = {"topic": "Bolo de fubá", "audience": "Quem cozinha", "niche": "Culinária"}
_FAMILY = {"visual_template": TEMPLATE_CARTAZ_DE_FEIRA}


async def _count() -> int:
    async with get_session_maker()() as session:
        rows = select(func.count()).select_from(CarouselProjectModel)
        return int(await session.scalar(rows) or 0)


async def _choose(project_id: str) -> None:
    async with get_session_maker()() as session:
        stored = await session.get(CarouselProjectModel, project_id)
        assert stored is not None
        stored.visual_template = TEMPLATE_CARTAZ_DE_FEIRA
        await session.commit()


# Scenario: Nobody gets a family without asking
# Scenario: A person picks a family for one carousel
@pytest.mark.parametrize(
    ("asked", "kept"),
    [
        ({}, None),
        ({"visual_template": None}, None),
        (_FAMILY, _FAMILY["visual_template"]),
    ],
)
async def test_a_carousel_keeps_the_design_it_was_given(
    client: AsyncClient, asked: dict[str, object], kept: str | None
) -> None:
    created = await client.post(_URL, json={**_BODY, **asked})
    assert created.status_code == 201, created.text
    assert created.json()["visual_template"] == kept
    again = await client.get(f"{_URL}/{created.json()['id']}")
    assert again.json()["visual_template"] == kept


# Scenario: A name nobody offers
@pytest.mark.parametrize("name", ["etiqueta", "neon_shell", "x"])
async def test_another_name_is_refused(client: AsyncClient, name: str) -> None:
    refused = await client.post(_URL, json={**_BODY, "visual_template": name})
    assert refused.status_code == 422
    assert await _count() == 0


# Scenario: A company keeps its own design
async def test_a_company_takes_no_family(client: AsyncClient, companies: None) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    body = {**_BODY, "content_mode": "educational"}
    refused = await client.post(_URL, json={**body, **_FAMILY}, headers=headers)
    assert refused.is_client_error
    assert await _count() == 0
    allowed = await client.post(_URL, json=body, headers=headers)
    assert allowed.status_code == 201, allowed.text


# Scenario: Every text is edited on the slide
async def test_the_editor_opens_the_family(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    await _choose(page.project_id)
    await page.load()
    palette = list(FAMILIES[TEMPLATE_CARTAZ_DE_FEIRA].palette)
    for language in ("pt", "en"):
        drawn = await page.client.get(
            f"{page.url}/drawing/{language}", headers=page.headers
        )
        assert drawn.status_code == 200, drawn.text
        assert drawn.json()["palette"] == palette
        assert drawn.json()["slide_selector"] == ".ig-slide-inner"
        assert f'data-family="{TEMPLATE_CARTAZ_DE_FEIRA}"' in drawn.json()["page"]
        assert 'data-edit="heading"' in drawn.json()["page"]


class _Refinement(CarouselRefinementMixin):
    def __init__(self, repository: PostgresCarouselRepository) -> None:
        self._repo = repository


# Scenario: The design cannot be rewritten by an instruction
async def test_its_rules_are_not_rewritten(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    await _choose(page.project_id)
    async with get_session_maker()() as session:
        refinement = _Refinement(PostgresCarouselRepository(session))
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        with pytest.raises(ValueError, match="design"):
            await refinement.refine_carousel_design(project.to_entity().id, "azul")
