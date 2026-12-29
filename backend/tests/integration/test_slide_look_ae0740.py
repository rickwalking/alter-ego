"""Give a slide its own look over HTTP, and find the texts it hides.

The last tests need the exporter's browser once per machine:
``uv run playwright install chromium-headless-shell``.

Gherkin: tests/features/slide_look_ae0740.feature
"""

from __future__ import annotations

from typing import cast
from unittest.mock import AsyncMock

import pytest

from rag_backend.api.routes.carousels import slide_editor_fit
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    STUDIOS,
    Json,
    Page,
    Studio,
    companies,
    studio,
    titled,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

LOOK: Json = {
    "backdrop": {"saturation": 0},
    "shade": {"strength": 60},
    "label": {"pt": "Novo", "en": "New"},
}
NO_LOOK: Json = {
    "version": 1,
    "backdrop": None,
    "shade": None,
    "label": None,
    "colors": None,
    "texts": {},
    "words": {},
    "moves": {},
    "parts": {},
    "signature": None,
}
WHITE_TITLE: Json = {"pt": {"heading": {"color": "#ffffff"}}}


def _with(look: Json, **more: object) -> Json:
    return {"index": 3, "look": look, **more}


async def _drawn(page: Page, language: str = "pt", version: int | None = None) -> str:
    chosen = f"?version={version}" if version else ""
    answer = await page.client.get(
        f"{page.url}/drawing/{language}{chosen}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


# Scenario: A look is kept and drawn
@pytest.mark.parametrize("finished", [False, True])
async def test_a_look_is_kept_and_drawn(studio: Studio, *, finished: bool) -> None:
    page = await studio.page(None, finished=finished)
    assert page.slide(3)["look"] == NO_LOOK
    saved = await page.put(_with(LOOK))
    assert saved.status_code == 200, saved.text

    drawn = await _drawn(page)
    assert "saturate(0%)" in drawn
    assert '<div class="look-label">Novo</div>' in drawn
    assert '<div class="look-label">New</div>' in await _drawn(page, "en")
    other = await studio.other_person(page, None)
    shade = cast(Json, cast(Json, other.slide(3)["look"])["shade"])
    assert shade["strength"] == 60
    assert other.seen["changed"] is True


# Scenario: A look that is not sent stays
# Scenario: A look is taken away
async def test_a_look_stays_until_it_is_taken_away(studio: Studio) -> None:
    page = await studio.page(None)
    await page.put(_with(LOOK))
    look = page.slide(3)["look"]
    assert (await page.put(titled(3))).status_code == 200
    assert page.slide(3)["look"] == look

    await page.put(_with({}))
    assert page.slide(3)["look"] == NO_LOOK
    assert "data-look" not in await _drawn(page)

    fresh = await studio.page(None)
    await fresh.put(_with(LOOK))
    await fresh.put(_with({}))
    assert fresh.seen["changed"] is False


# Scenario: An earlier look is put back
async def test_an_earlier_look_is_put_back(studio: Studio) -> None:
    page = await studio.page(None)
    await page.put(_with(LOOK))
    assert "saturate(0%)" not in await _drawn(page, "pt", version=1)
    assert "saturate(0%)" in await _drawn(page, "pt", version=2)

    first = await page.client.get(f"{page.url}/versions/1", headers=page.headers)
    assert (await page.put(*first.json()["slides"])).status_code == 200

    assert page.slide(3)["look"] == NO_LOOK
    assert "saturate(0%)" not in await _drawn(page)


# Scenario: A look that cannot be drawn
@pytest.mark.parametrize(
    "look",
    [
        {"backdrop": {"color": "red"}},
        {"shade": {"strength": 101}},
        {"frame": {"kind": "circle"}},
        {"version": 2},
    ],
)
async def test_a_look_that_cannot_be_drawn_is_refused(
    studio: Studio, look: Json
) -> None:
    page = await studio.page(None)
    assert (await page.put(_with(look))).status_code == 422
    assert (await page.load())["changed"] is False


@pytest.mark.parametrize("company", STUDIOS)
async def test_the_page_knows_which_studio_has_backgrounds(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company)
    answer = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert answer.json()["backgrounds"] is (company is None)


# Scenario: A text too close to its background
async def test_an_unreadable_slide_is_not_approved(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(None)
    monkeypatch.setattr(
        slide_editor_fit, "overflowing", AsyncMock(return_value=frozenset())
    )
    looked = AsyncMock(return_value={"text_unreadable": frozenset({3})})
    monkeypatch.setattr(slide_editor_fit, "hidden_texts", looked)

    refused = await page.put(_with(LOOK, approved=True))

    assert refused.status_code == 422, refused.text
    issues = cast(list[Json], refused.json()["detail"]["issues"])
    assert {(each["code"], each["slide_index"]) for each in issues} == {
        ("text_unreadable", 3)
    }
    looked.reset_mock()
    light = {"texts": {"pt": {"heading": {"weight": 300}}}}
    assert (await page.put(_with(light, approved=True))).status_code == 200
    looked.assert_not_awaited()


async def _hidden_texts(page: Page, language: str = "pt") -> list[Json]:
    answer = await page.client.get(
        f"{page.url}/slides/3/readability/{language}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(list[Json], answer.json())


# Scenario: A colour in the place of a picture that was not made
async def test_a_slide_of_colour_does_not_miss_its_picture(studio: Studio) -> None:
    page = await studio.page(None, finished=True)

    async def _missing() -> list[int]:
        drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
        return cast(list[int], drawn.json()["without_picture"])

    before = await _missing()
    assert 3 in before
    await page.put(_with({"backdrop": {"source": "gradient"}}, approved=False))
    assert await _missing() == [each for each in before if each != 3]


# Scenario: A slide that does not exist
async def test_nothing_is_said_of_a_slide_that_does_not_exist(studio: Studio) -> None:
    page = await studio.page(None)
    answer = await page.client.get(
        f"{page.url}/slides/99/readability/pt", headers=page.headers
    )
    assert answer.status_code == 404


# Scenario: A text too close to its background
# Scenario: A look the texts can be read on
async def test_the_browser_finds_a_text_that_is_hidden(studio: Studio) -> None:
    page = await studio.page(None)
    assert await _hidden_texts(page) == []
    white = {"source": "flat", "color": "#ffffff"}
    await page.put(_with({"backdrop": white, "texts": WHITE_TITLE}))
    (issue,) = await _hidden_texts(page)
    assert (issue["code"], issue["slide_index"], issue["locale"]) == (
        "text_unreadable",
        3,
        "pt",
    )
    assert await _hidden_texts(page, "en") == []
    dark = {"source": "flat", "color": "#101418"}
    await page.put(_with({"backdrop": dark, "texts": WHITE_TITLE}))
    assert await _hidden_texts(page) == []


# Scenario: Only the colour a person chose is judged
@pytest.mark.parametrize(("color", "hidden"), [("#101040", False), ("#f2755c", True)])
async def test_a_company_text_with_a_colour(
    studio: Studio, color: str, *, hidden: bool
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    texts: Json = {"pt": {"heading": {"color": color}}}
    assert (await page.put(_with({"texts": texts}))).status_code == 200
    assert bool(await _hidden_texts(page)) is hidden


async def test_another_studio_cannot_ask(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    headers = await studio.people(NEW_COMPANY)
    answer = await page.client.get(
        f"{page.url}/slides/3/readability/pt", headers=headers
    )
    assert answer.status_code == 404
