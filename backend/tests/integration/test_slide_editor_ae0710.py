"""Edit a carousel's slides over HTTP: open, save, approve and lock.

Gherkin: tests/features/slide_editor_ae0710.feature
"""

from __future__ import annotations

from typing import cast

import pytest
from sqlalchemy import func, select, update

from rag_backend.api.routes.carousels import slide_editor
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_STATUS_IN_PROGRESS,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    SlideDraftModel,
    SlideDraftVersionModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import stored_rows
from tests.support.slide_editor_pages import (
    HEADING,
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


async def _stored(page: Page) -> CarouselProjectModel:
    async with get_session_maker()() as session:
        found = await session.get(CarouselProjectModel, page.project_id)
        assert found is not None
        return found


async def _drafts() -> int:
    async with get_session_maker()() as session:
        drafts = await session.scalar(select(func.count(SlideDraftModel.revision)))
        kept = await session.scalar(select(func.count(SlideDraftVersionModel.number)))
        return (drafts or 0) + (kept or 0)


# Scenario: Typing changes the slide
# Scenario: A company added later edits its slides
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("finished", [False, True])
async def test_a_typed_title_is_drawn_and_kept(
    studio: Studio, company: str | None, *, finished: bool
) -> None:
    page = await studio.page(company, finished=finished)
    assert page.seen["revision"] == 0
    assert page.seen["languages"] == ["pt", "en"]
    assert page.seen["changed"] is False
    before = await stored_rows(page.project_id)

    if finished:
        assert (await page.put({"index": 3})).status_code == 200
    saved = await page.put(titled(3))
    assert saved.status_code == 200, saved.text
    drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert drawn.status_code == 200, drawn.text
    assert drawn.json()["revision"] == page.seen["revision"]
    assert f'data-edit="heading">{HEADING}</slide-text>' in drawn.json()["page"]

    reloaded = await studio.other_person(page, company)
    texts = cast(dict[str, Json], reloaded.slide(3)["texts"])
    assert texts["pt"]["heading"] == HEADING
    assert reloaded.seen["changed"] is True
    assert reloaded.seen["saved_at"]
    assert await stored_rows(page.project_id) == before


# Scenario: A carousel nobody edited
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("finished", [False, True])
async def test_looking_at_the_slides_writes_nothing(
    studio: Studio, company: str | None, *, finished: bool
) -> None:
    page = await studio.page(company, finished=finished)
    before, project = await stored_rows(page.project_id), await _stored(page)
    for path in ("", "/drawing/pt", "/drawing/en", "/versions"):
        answer = await page.client.get(f"{page.url}{path}", headers=page.headers)
        assert answer.status_code == 200, answer.text
    assert await _drafts() == 0
    assert await stored_rows(page.project_id) == before
    after = await _stored(page)
    assert (after.lock_version, after.updated_at) == (
        project.lock_version,
        project.updated_at,
    )
    assert studio.still.patched == {}


# Scenario: Someone else saved first
async def test_an_older_save_is_refused_and_nothing_is_lost(studio: Studio) -> None:
    first = await studio.page(TEST_COMPANY)
    second = await studio.other_person(first, TEST_COMPANY)
    assert (await first.put(titled(3))).status_code == 200

    refused = await second.put(titled(3, "Outra pessoa escreveu isto"))

    assert refused.status_code == 409
    assert refused.json()["detail"] == "slide_draft_changed"
    now = await second.load()
    texts = cast(dict[str, Json], second.slide(3)["texts"])
    assert (now["revision"], texts["pt"]["heading"]) == (1, HEADING)
    assert (await second.put(titled(4, "Outra pessoa escreveu"))).status_code == 200
    assert (await first.finish()).status_code == 409


# Scenario: The carousel's own slides changed
async def test_a_draft_of_rewritten_slides_is_not_saved(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    await page.put(titled(3))
    state = studio.still.states[page.project_id]
    slides = cast(list[dict[str, Json]], state["localized_slides"])
    slides[2]["presentation_pt"]["heading"] = "O revisor pediu outro texto"

    assert (await page.put(titled(3))).status_code == 409

    now = await page.load()
    texts = cast(dict[str, Json], page.slide(3)["texts"])
    assert texts["pt"]["heading"] == "O revisor pediu outro texto"
    assert now["changed"] is False
    listed = await page.client.get(f"{page.url}/versions", headers=page.headers)
    newest = listed.json()[0]["number"]
    kept = await page.client.get(f"{page.url}/versions/{newest}", headers=page.headers)
    assert kept.json()["slides"][2]["texts"]["pt"]["heading"] == HEADING


# Scenario: An approved slide is locked
# Scenario: A company added later edits its slides
@pytest.mark.parametrize("company", STUDIOS)
async def test_an_approved_slide_waits_to_be_reopened(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company)
    approved = await page.put({"index": 3, "approved": True})
    assert approved.status_code == 200, approved.text

    refused = await page.put({**titled(3), "approved": True})
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "slide_locked"
    assert refused.json()["detail"]["slide_index"] == 3
    larger = {"index": 3, "approved": True, "sizes": {"pt": {"heading": 1}}}
    assert (await page.put(larger)).status_code == 422

    assert (await page.put({"index": 3, "approved": False})).status_code == 200
    assert (await page.put(titled(3))).status_code == 200


# Scenario: Text that does not fit
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_long_text_holds_the_approval(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company)
    long = "Palavras demais para este lugar " * 6
    assert (await page.put(titled(3, long))).status_code == 200
    pointed = cast(list[Json], page.seen["issues"])
    assert {(each["slide_index"], each["field"]) for each in pointed} >= {
        (3, "heading")
    }

    refused = await page.put({**titled(3, long), "approved": True})

    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert detail["code"] == "slides_held"
    assert any(each["field"] == "heading" for each in detail["issues"])
    assert (await page.put({"index": 4, "approved": True})).status_code == 200


# Scenario: A text that has no place on the slide
@pytest.mark.parametrize(
    "slide",
    [
        {"index": 3, "texts": {"pt": {"citation": "Outra lei"}}},
        {"index": 3, "texts": {"pt": {"summary_points[0].title": "Novo"}}},
        {"index": 99},
    ],
)
async def test_a_text_without_a_place_is_refused(studio: Studio, slide: Json) -> None:
    page = await studio.page(TEST_COMPANY)
    refused = await page.put(slide)
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "unknown_text"


# Scenario: The texts are being written
async def test_slides_wait_while_a_run_may_write_them(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_CONTENT)
    studio.still.states[page.project_id]["phase_status"] = PHASE_STATUS_IN_PROGRESS
    assert (await page.load())["running"] is True
    busy = await page.put(titled(3))
    assert busy.status_code == 409
    assert busy.json()["detail"] == "resume_already_in_progress"
    assert await _drafts() == 0


# Scenario: The carousel changes while a save is checked
@pytest.mark.parametrize(
    ("change", "text", "code"),
    [
        ({"phase_status": "in_progress"}, None, "resume_already_in_progress"),
        ({"lock_version": 99}, "Outro texto", "slide_draft_changed"),
    ],
)
async def test_a_save_is_refused_when_the_carousel_moved_meanwhile(
    studio: Studio,
    monkeypatch: pytest.MonkeyPatch,
    change: dict[str, str | int],
    text: str | None,
    code: str,
) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_CONTENT)
    state = studio.still.states[page.project_id]

    async def moved_meanwhile(*_checked: object) -> None:
        async with get_session_maker()() as session:
            await session.execute(
                update(CarouselProjectModel)
                .where(CarouselProjectModel.id == page.project_id)
                .values(**change)
            )
            await session.commit()
        if text:
            slides = cast(list[dict[str, Json]], state["localized_slides"])
            slides[1]["presentation_pt"]["heading"] = text

    monkeypatch.setattr(slide_editor, "_refuse_unfit", moved_meanwhile)
    refused = await page.put(titled(3))

    assert refused.status_code == 409
    assert refused.json()["detail"] == code
    assert await _drafts() == 0


async def test_slides_not_written_yet_cannot_be_opened(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    for state in ({"current_phase": "outline"}, {"current_phase": "content"}):
        studio.still.states[page.project_id] = dict(state)
        answer = await page.client.get(page.url, headers=page.headers)
        assert answer.status_code == 422
        assert answer.json()["detail"]["code"] == "slides_not_ready"


# Scenario: An earlier version is put back
async def test_versions_can_be_seen_and_put_back(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    await page.put(titled(3))
    listed = await page.client.get(f"{page.url}/versions", headers=page.headers)
    assert [(each["number"], each["kind"]) for each in listed.json()] == [
        (2, "edit"),
        (1, "start"),
    ]
    assert listed.json()[0]["saved_by"] == "Member"

    drawn = await page.client.get(
        f"{page.url}/drawing/pt?version=1", headers=page.headers
    )
    assert HEADING not in drawn.json()["page"]
    first = await page.client.get(f"{page.url}/versions/1", headers=page.headers)
    assert first.json()["slides"][2]["texts"] != page.slide(3)["texts"]
    assert (await page.put(*first.json()["slides"])).status_code == 200
    assert page.seen["changed"] is False
    missing = await page.client.get(f"{page.url}/versions/9", headers=page.headers)
    assert missing.status_code == 404


# Scenario: A company sees only its own slides
async def test_another_studios_slides_do_not_exist(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    await page.put(titled(3))
    client, body = page.client, page.token
    outsiders = [await studio.people(NEW_COMPANY), {"Authorization": ""}]
    for headers, status in zip(outsiders, (404, 401), strict=True):
        answers = [
            await client.get(page.url, headers=headers),
            await client.put(page.url, json={**body, "slides": []}, headers=headers),
            await client.get(f"{page.url}/drawing/pt", headers=headers),
            await client.get(
                f"{page.url}/files/fonts/caveat-latin-700.woff2", headers=headers
            ),
            await client.get(f"{page.url}/versions", headers=headers),
            await client.get(f"{page.url}/versions/1", headers=headers),
            await client.post(f"{page.url}/finish", json=body, headers=headers),
        ]
        assert [answer.status_code for answer in answers] == [status] * 7


async def test_a_drawing_loads_only_its_own_files(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    images = studio.folder / "images"
    images.mkdir()
    (images / "slide-01.png").write_bytes(b"picture")
    (studio.folder / "secret.txt").write_text("not for a page")
    drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    fonts = [
        part.split('"')[0].split(")")[0].strip("'")
        for part in drawn.json()["page"].split(f"{page.url}/files/")[1:]
        if part.startswith("fonts/")
    ]
    assert fonts
    for name, status in (
        ("images/slide-01.png", 200),
        (fonts[0], 200),
        ("images/none.png", 404),
        ("secret.txt", 404),
        ("images/%2e%2e/secret.txt", 404),
        ("fonts/other.woff2", 404),
    ):
        got = await page.client.get(f"{page.url}/files/{name}", headers=page.headers)
        assert got.status_code == status, name
