"""Generated pictures for a company over HTTP: the choice, the editor and the limits.

Gherkin: tests/features/company_picture_styles_ae0814.feature
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import func, select

from rag_backend.domain.constants.visual_templates import SCENE_TEMPLATES
from rag_backend.domain.models.slide_look import chosen_file
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import (
    CoverPhoto,
    company_chosen,
    stamp_chosen_profile,
)
from tests.integration.test_asked_pictures_ae0754 import (
    Designer,
    _ask,
    _code,
    _ended,
    database_url,
    designer,
)
from tests.support.company_deck import company_slides
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.etiqueta_deck import export_deck, page_for
from tests.support.finished_carousel import draw_scene
from tests.support.new_company import NEW_COMPANY
from tests.support.pictured_company import (
    WITH_OBJECT,
    pictured_project,
    put_scenes,
)
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "database_url", "designer", "studio", "workflow"]

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_BODY = {
    "topic": "Quem recebe",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_OWN_DRAWING = "template_draws_its_own"


async def _rows() -> list[CarouselProjectModel]:
    async with get_session_maker()() as session:
        return list(await session.scalars(select(CarouselProjectModel)))


# Scenario: A company asks for pictures in a style
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_company_asks_for_a_style(
    client: AsyncClient, companies: None, company: str
) -> None:
    headers = signed_in(await company_user(company))
    body = {**_BODY, "pictures": "generated", "image_style": "cinematic"}
    made = await client.post(_URL, json=body, headers=headers)
    assert made.status_code == 201, made.text
    assert made.json()["image_style"] == "cinematic"
    (row,) = await _rows()
    snapshot = cast(Json, row.business_profile_snapshot)
    assert '"pictures": "generated"' in str(snapshot).replace("'", '"')
    assert cast(Json, row.theme_snapshot)["mode"] == "dark"


# Scenario: A company without a choice
# Scenario: The drawings are chosen by name
async def test_no_choice_is_stored_as_before(
    client: AsyncClient, companies: None
) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    for more in ({}, {"pictures": None}, {"pictures": "drawn"}):
        made = await client.post(_URL, json={**_BODY, **more}, headers=headers)
        assert made.status_code == 201, made.text
    first, *others = await _rows()
    assert "'pictures'" not in str(first.business_profile_snapshot)
    for row in others:
        assert row.business_profile_snapshot == first.business_profile_snapshot
        assert row.theme_snapshot is None


async def _refused(client: AsyncClient, company: str | None, body: Json) -> object:
    user = company and signed_in(await company_user(company))
    answer = await client.post(
        _URL, json={**_BODY, **body}, headers=user or await admin_headers()
    )
    assert answer.status_code == 422, answer.text
    async with get_session_maker()() as session:
        rows = select(func.count()).select_from(CarouselProjectModel)
        assert await session.scalar(rows) == 0
    return answer.json()["detail"]


# Scenario: The personal studio has no such choice
# Scenario: A design that draws every slide itself
# Scenario: A word nobody knows
async def test_what_is_not_offered_is_refused(
    client: AsyncClient, companies: None
) -> None:
    generated: Json = {"pictures": "generated"}
    for choice in ("generated", "drawn"):
        found = await _refused(client, None, {"pictures": choice})
        assert found == "pictures_not_a_choice_in_this_studio"
    for family in sorted(SCENE_TEMPLATES):
        body = {**generated, "visual_template": family}
        found = await _refused(client, TEST_COMPANY, body)
        assert found == "design_takes_no_pictures"
    assert await _refused(client, TEST_COMPANY, {"pictures": "painted"})


async def _with_pictures(page: Page, cover: CoverPhoto | None = None) -> None:
    """Store the choice with the carousel of ``page``, and the cover if one is chosen."""
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        project = row.to_entity()
        with company_chosen(TEST_COMPANY):
            stamp_chosen_profile(project, "generated", cover)
        row.business_profile_snapshot = project.business_profile_snapshot
        await session.commit()


async def _drawing(page: Page) -> Json:
    answer = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert answer.status_code == 200, answer.text
    return cast(Json, answer.json())


# Scenario: A picture that is missing
# Scenario: Back to the drawing
async def test_the_editor_names_the_missing_picture(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    assert (await _drawing(page))["without_picture"] == []
    await _with_pictures(page)
    put_scenes(studio.folder, 1, 4, 5, 6)
    drawing = await _drawing(page)
    assert drawing["without_picture"] == [3]
    assert "/files/images/slide_4.jpg?" in str(drawing["page"])

    await page.load()
    saved = await page.put({"index": 3, "look": {"backdrop": {"source": "flat"}}})
    assert saved.status_code == 200, saved.text
    assert (await _drawing(page))["without_picture"] == []


# Scenario: No picture lies under a chosen cover
async def test_no_picture_lies_under_a_chosen_cover(studio: Studio) -> None:
    """The scenario is in ``company_cover_choice_ae0815.feature``."""
    page = await studio.page(TEST_COMPANY, finished=True)
    put_scenes(studio.folder, 3, 4, 5, 6)
    await _with_pictures(page)
    assert (await _drawing(page))["without_own_picture"] == [2, 7, 8]
    name = "a" * 32 + ".jpg"
    await _with_pictures(page, CoverPhoto(picture=name))
    assert (await _drawing(page))["without_own_picture"] == [1, 2, 7, 8]
    chosen = studio.folder / chosen_file(name)
    chosen.parent.mkdir(parents=True, exist_ok=True)
    draw_scene(chosen)
    await page.load()
    saved = await page.put({"index": 1, "look": {"backdrop": {"picture": name}}})
    assert saved.status_code == 200, saved.text
    drawing = await _drawing(page)
    assert drawing["without_own_picture"] == [1, 2, 7, 8]
    assert 1 not in cast(list[int], drawing["without_picture"])
    put_scenes(studio.folder, 1)
    assert (await _drawing(page))["without_own_picture"] == [2, 7, 8]


# Scenario: Another picture is asked for in the editor
# Scenario: A slide that could not show a picture
async def test_another_picture_is_asked_for(studio: Studio, designer: Designer) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    assert _code(await _ask(page)) == _OWN_DRAWING
    await _with_pictures(page)
    put_scenes(studio.folder, *WITH_OBJECT)
    for slide in (2, 7, 8):
        assert _code(await _ask(page, slide)) == _OWN_DRAWING
    asked = await _ask(page)
    assert asked.status_code == 202, asked.text
    ready, left = await _ended(page)
    assert (ready["state"], left) == ("ready", 19)
    assert len(designer.painter.drawn) == 1


# Scenario: The picture takes the place of the drawing
# Scenario: A picture that is missing
async def test_the_files_are_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_companies(monkeypatch)
    put_scenes(tmp_path, 1, 4, 5, 6)
    project = pictured_project(output_dir=str(tmp_path))
    page = page_for(project, company_slides(), "pt")
    files = await export_deck(page, tmp_path)
    assert len(files) == 8
    with Image.open(files[0]) as shown, Image.open(files[2]) as drawn:
        places = [(each.width // 2, each.height // 4) for each in (shown, drawn)]
        picture = shown.convert("RGB").getpixel(places[0])
        drawing = drawn.convert("RGB").getpixel(places[1])
    assert max(picture) - min(picture) < 30
    assert max(drawing) - min(drawing) > 30
