"""Two personas of one studio sign their own carousels, over HTTP.

Gherkin: tests/features/persona_signs_ae0776.feature
"""

from __future__ import annotations

import base64
from io import BytesIO
from typing import cast

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import func, select

from rag_backend.application.services.carousel.editorial_distribution_persist import (
    LocalizedCopyProjection,
    project_localized_copy_to_database,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import PersonaProfileModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.support.company_users import admin_headers
from tests.support.identity_scan import find_identity
from tests.support.slide_editor import review_state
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
ANA = {"name": "Ana Prado", "handle": "anaprado", "website": "anaprado.com"}
RUI = {"name": "Rui Neto", "handle": "@ruineto"}


def _photo() -> str:
    written = BytesIO()
    Image.new("RGB", (500, 400), "blue").save(written, "PNG")
    return f"data:image/png;base64,{base64.b64encode(written.getvalue()).decode()}"


async def _persona(client: AsyncClient, name: str, identity: Json | None) -> Json:
    answer = await client.post(
        "/api/personas",
        json={"name": name, "public_identity": identity},
        headers=await admin_headers(),
    )
    assert answer.status_code == 201, answer.text
    return cast(Json, answer.json())


async def _drawn(page: Page, language: str) -> str:
    answer = await page.client.get(
        f"{page.url}/drawing/{language}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


async def _page_of(studio: Studio, persona: Json, *, finished: bool = False) -> Page:
    persona_id = str(persona["id"])
    return await studio.page(None, finished=finished, persona_id=persona_id)


# Scenario: The last slide shows the persona and nothing of the studio
@pytest.mark.parametrize("finished", [False, True])
async def test_two_personas_of_one_studio(studio: Studio, *, finished: bool) -> None:
    ana = await _persona(studio.client, "Ana", {**ANA, "photo": _photo()})
    rui = await _persona(studio.client, "Rui", RUI)
    of_ana = await _page_of(studio, ana, finished=finished)
    of_rui = await _page_of(studio, rui, finished=finished)
    assert of_ana.seen["signature"] == {**ANA, "photo": True}
    for language in ("pt", "en"):
        page, other = await _drawn(of_ana, language), await _drawn(of_rui, language)
        assert "Ana Prado" in page
        assert "@anaprado" in page
        assert "data:image/jpeg;base64," in page
        assert "Rui Neto" in other
        assert "Ana" not in other
        assert find_identity(page) == find_identity(other) == []


# Scenario: What a persona does not have is left out and said in the editor
async def test_the_editor_says_what_is_missing(studio: Studio) -> None:
    page = await _page_of(studio, await _persona(studio.client, "Sem nada", None))
    codes = {
        each["code"]: each["blocking"] for each in cast(list[Json], page.seen["issues"])
    }
    assert codes["signature_name_missing"] is False
    assert codes["signature_handle_missing"] is False
    assert find_identity(await _drawn(page, "pt")) == []


# Scenario: The studio's own persona signs as before
async def test_the_studios_persona_signs_as_the_studio(studio: Studio) -> None:
    plain = await studio.page(None)
    own = await _page_of(studio, await _persona(studio.client, "Pedro", None))
    assert own.seen["signature"] == plain.seen["signature"]
    assert "Pedro Marins" in await _drawn(own, "pt")
    async with get_session_maker()() as session:
        stored = await session.get(CarouselProjectModel, own.project_id)
        assert stored is not None
        assert stored.author_identity is None


# Scenario: The studio's own persona changes only what it filled in
async def test_the_studios_persona_with_a_new_handle(studio: Studio) -> None:
    persona = await _persona(studio.client, "pedro ", {"handle": "novo"})
    page = await _page_of(studio, persona)
    seen = cast(Json, page.seen["signature"])
    assert (seen["name"], seen["handle"]) == ("Pedro Marins", "novo")


# Scenario: A carousel that exists does not change by itself
async def test_a_change_of_the_persona_leaves_its_carousels(studio: Studio) -> None:
    persona = await _persona(studio.client, "Ana", {**ANA, "photo": _photo()})
    kept = cast(Json, persona["public_identity"])["photo"]
    page = await _page_of(studio, persona)
    changed = await studio.client.put(
        f"/api/personas/{persona['id']}",
        json={"public_identity": {"name": "Outra", "photo": kept}},
        headers=page.headers,
    )
    assert changed.status_code == 200, changed.text
    now = changed.json()["public_identity"]
    assert (now["name"], now["handle"], now["photo"]) == ("Outra", "", kept)
    assert cast(Json, (await page.load())["signature"])["name"] == "Ana Prado"

    left = await studio.client.put(
        f"/api/personas/{persona['id']}", json={"name": "Ana P"}, headers=page.headers
    )
    assert left.json()["public_identity"] == now
    emptied = await studio.client.put(
        f"/api/personas/{persona['id']}",
        json={"public_identity": None},
        headers=page.headers,
    )
    assert emptied.json()["public_identity"] is None


# Scenario: The signature of one carousel is changed in the editor
async def test_one_carousel_is_signed_otherwise(studio: Studio) -> None:
    page = await _page_of(studio, await _persona(studio.client, "Ana", ANA))
    slides = cast(list[Json], page.seen["slides"])
    last = slides[-1]["index"]
    saved = await page.put({
        "index": last,
        "look": {"signature": {"name": "Bia", "handle": "bia", "photo": "none"}},
    })
    assert saved.status_code == 200, saved.text
    for language in ("pt", "en"):
        drawn = await _drawn(page, language)
        assert "@bia" in drawn
        assert "Ana Prado" not in drawn
    texts = cast(dict[str, Json], page.slide(cast(int, last))["texts"])
    assert "@bia" in cast(str, texts["pt"]["closing_line"])


# Scenario: The texts follow a signature changed in the editor
async def test_the_caption_follows_the_last_slide(studio: Studio) -> None:
    ana = await _persona(studio.client, "Ana", ANA)
    page = await _page_of(studio, ana, finished=True)
    records = cast(list[Json], review_state(None)["localized_slides"])
    look = {"signature": {"name": "Bia", "website": ""}}
    async with get_session_maker()() as session:
        stored = await session.get(CarouselProjectModel, page.project_id)
        assert stored is not None
        stored.caption = "Uma legenda.\n\nPor Ana Prado · @anaprado · anaprado.com"
        await session.commit()
        await project_localized_copy_to_database(
            LocalizedCopyProjection(
                db=session,
                project_id=page.project_id,
                localized_slides=[{**records[-1], "look": look}],
            )
        )
        await session.commit()
    async with get_session_maker()() as session:
        after = await session.get(CarouselProjectModel, page.project_id)
        assert after is not None
        assert after.caption == "Uma legenda.\n\nPor Bia · @anaprado"


# Scenario: A photo that is no picture is refused
async def test_a_photo_that_is_no_picture(client: AsyncClient) -> None:
    answer = await client.post(
        "/api/personas",
        json={
            "name": "Ana",
            "public_identity": {"photo": "data:image/png;base64,QUJD"},
        },
        headers=await admin_headers(),
    )
    assert answer.status_code == 422
    async with get_session_maker()() as session:
        stored = await session.scalar(select(func.count(PersonaProfileModel.id)))
    assert stored == 0
