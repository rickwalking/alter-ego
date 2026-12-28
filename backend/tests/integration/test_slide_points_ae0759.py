"""Change the points of a slide over HTTP.

Gherkin: tests/features/slide_points_ae0759.feature
"""

from __future__ import annotations

from typing import cast

import pytest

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
POINTS = "summary_points"
NEW = "Um ponto escrito agora"


def _summary(page: Page) -> Json:
    slides = cast(list[Json], page.seen["slides"])
    return next(each for each in slides if POINTS in cast(Json, each["lists"]))


def _last_replaced(slide: Json) -> Json:
    """The slide with its last point out and a new one first."""
    icons = cast(dict[str, list[str]], slide["lists"])[POINTS]
    texts: dict[str, dict[str, str]] = {}
    for language, own in cast(dict[str, dict[str, str]], slide["texts"]).items():
        texts[language] = {p: t for p, t in own.items() if not p.startswith(POINTS)}
        for text in ("title", "body"):
            texts[language][f"{POINTS}[0].{text}"] = NEW
            for at in range(len(icons) - 1):
                texts[language][f"{POINTS}[{at + 1}].{text}"] = own[
                    f"{POINTS}[{at}].{text}"
                ]
    return {
        "index": slide["index"],
        "texts": texts,
        "lists": {POINTS: ["rocket", *icons[:-1]]},
    }


async def _drawn(page: Page, language: str, version: int | None = None) -> str:
    chosen = f"?version={version}" if version else ""
    answer = await page.client.get(
        f"{page.url}/drawing/{language}{chosen}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


# Scenario: A new point with an icon
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("finished", [False, True])
async def test_other_points_are_kept_and_drawn(
    studio: Studio, company: str | None, *, finished: bool
) -> None:
    page = await studio.page(company, finished=finished)
    before = _summary(page)
    sent = _last_replaced(before)
    saved = await page.put(sent)
    assert saved.status_code == 200, saved.text
    for language in ("pt", "en"):
        assert NEW in await _drawn(page, language)
    other = await studio.other_person(page, company)
    assert _summary(other)["lists"] == sent["lists"]
    assert _summary(other)["texts"] == sent["texts"]
    assert _summary(other)["changed"] is True

    back = {key: before[key] for key in ("index", "texts", "lists")}
    assert (await page.put(back)).status_code == 200
    assert page.seen["changed"] is False
    assert _summary(page)["approved"] is finished


LABELS = [("com nome", "named"), ("sem nome", "unnamed"), ("outro nome", "new name")]


# Scenario: A label belongs to its point
async def test_a_label_moves_with_its_point_and_can_be_written(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    index = cast(int, _summary(page)["index"])
    (state,) = studio.still.states.values()
    slides = cast(list[Json], state["localized_slides"])
    stored = next(each for each in slides if each["slide_index"] == index)
    labels = [{"pt": pt, "en": en} for pt, en in LABELS]
    stored["visual"] = {"object": "tags", "labels": labels}
    await page.load()
    before = _summary(page)
    sent = _last_replaced(before)
    texts = cast(dict[str, dict[str, str]], sent["texts"])
    own = cast(dict[str, dict[str, str]], before["texts"])
    for language, word in (("pt", "e agora?"), ("en", "what now?")):
        texts[language][f"{POINTS}[0].label"] = word
        for at in (1, 2):
            texts[language][f"{POINTS}[{at}].label"] = own[language][
                f"{POINTS}[{at - 1}].label"
            ]
    assert (await page.put(sent)).status_code == 200
    drawn = await _drawn(page, "en")
    assert [drawn.count(f">{word}<") for word in ("what now?", "unnamed")] == [1, 1]
    assert ">new name<" not in drawn
    limits = cast(dict[str, Json], _summary(page)["limits"])
    limit = cast(Json, limits["pt"][f"{POINTS}[3].label"])
    assert limit["max_characters"] == 18
    back = {key: before[key] for key in ("index", "texts", "lists")}
    assert (await page.put(back)).status_code == 200
    assert page.seen["changed"] is False


# Scenario: An earlier version with other points
async def test_an_earlier_version_shows_its_points(studio: Studio) -> None:
    page = await studio.page(None)
    before = _summary(page)
    await page.put(_last_replaced(before))
    assert NEW not in await _drawn(page, "pt", version=1)
    first = await page.client.get(f"{page.url}/versions/1", headers=page.headers)
    older = next(e for e in first.json()["slides"] if e["index"] == before["index"])
    assert older["lists"] == before["lists"]
    assert (await page.put(*first.json()["slides"])).status_code == 200
    assert page.seen["changed"] is False


# Scenario: What cannot be a point
@pytest.mark.parametrize(
    "lists", [{"features": ["eye"]}, {POINTS: ["skull"]}, {POINTS: ["eye"] * 7}]
)
async def test_what_cannot_be_a_point_is_refused(studio: Studio, lists: Json) -> None:
    page = await studio.page(None)
    index = _summary(page)["index"]
    assert (await page.put({"index": index, "lists": lists})).status_code == 422
    assert (await page.load())["changed"] is False


# Scenario: Work kept before points could change
async def test_a_page_that_knows_no_points_changes_none(studio: Studio) -> None:
    page = await studio.page(None)
    index = cast(int, _summary(page)["index"])
    await page.put(_last_replaced(_summary(page)))
    points = _summary(page)["lists"]
    assert (await page.put(titled(index))).status_code == 200
    assert _summary(page)["lists"] == points


# Scenario: Another icon
async def test_the_icons_to_choose_come_along(studio: Studio) -> None:
    page = await studio.page(None)
    icons = cast(list[dict[str, str]], page.seen["icons"])
    assert {"rocket", "eye", "umbrella"} <= {each["name"] for each in icons}
    assert all(each["drawing"].startswith("<svg") for each in icons)
