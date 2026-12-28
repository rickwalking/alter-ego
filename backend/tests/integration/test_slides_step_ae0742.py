"""The slides and their pictures as one step, over HTTP.

Gherkin: tests/features/slides_step_ae0742.feature
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import delete, select, update

from rag_backend.api.routes.carousels import slide_editor, slide_editor_fit
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
)
from rag_backend.domain.constants.content_feedback import (
    STATE_FIELD_CONTENT_ARTIFACTS_PARKED,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CarouselPictureStartModel,
    SlideDraftModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.support.company_users import company_user, signed_in
from tests.support.served_companies import TEST_COMPANY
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

_BUSY = "in_progress"
_WRITTEN = {STATE_FIELD_CONTENT_ARTIFACTS_PARKED: True}
_FLAT = {"backdrop": {"source": "flat", "color": "#101010"}}


@pytest.fixture(autouse=True)
def _every_text_fits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        slide_editor_fit, "overflowing", AsyncMock(return_value=frozenset())
    )
    monkeypatch.setattr(slide_editor, "unfit_texts", AsyncMock(return_value=()))


async def _ask(page: Page) -> Response:
    return await page.client.post(
        f"{page.url}/pictures", json=page.token, headers=page.headers
    )


async def _runs(page: Page) -> list[Json]:
    own = GenerationRunModel.carousel_project_id == page.project_id
    async with get_session_maker()() as session:
        rows = await session.scalars(select(GenerationRunModel.payload).where(own))
        return [dict(each) for each in rows]


async def _change(page: Page, **values: object) -> None:
    async with get_session_maker()() as session:
        await session.execute(
            update(CarouselProjectModel)
            .where(CarouselProjectModel.id == page.project_id)
            .values(**values)
        )
        await session.commit()


def _pictures(page: Page) -> str:
    return str(cast(Json, page.seen["pictures"])["state"])


def _heading(page: Page) -> str:
    texts = cast(dict[str, Json], page.slide(3)["texts"])
    return str(texts["pt"]["heading"])


async def _starting(studio: Studio, company: str | None) -> Page:
    """The pictures were asked for, and the approval of the texts is queued."""
    page = await studio.page(company, phase=PHASE_CONTENT)
    asked = await _ask(page)
    assert asked.status_code == 200, asked.text
    studio.still.states[page.project_id].update(_WRITTEN, phase_status=_BUSY)
    await page.load()
    return page


# Scenario: A person asks for the pictures
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("phase", [PHASE_CONTENT, PHASE_DESIGN])
async def test_asking_for_the_pictures_approves_the_texts_as_edited(
    studio: Studio, company: str | None, phase: str
) -> None:
    page = await studio.page(company, phase=phase)
    assert _pictures(page) == "asked"
    assert (await page.put(titled(3))).status_code == 200

    asked = await _ask(page)

    assert asked.status_code == 200, asked.text
    assert asked.json() == {"outcome": "started"}
    (run,) = await _runs(page)
    assert run["action"] == "approve"
    sent = cast(Json, run["structured_feedback"])["edited_localized_slides"]
    (slide,) = cast(list[dict[str, Json]], sent)
    assert slide["presentation_pt"]["heading"] == HEADING
    async with get_session_maker()() as session:
        assert await session.get(CarouselPictureStartModel, page.project_id)
        kept = await session.scalars(select(SlideDraftModel.project_id))
        assert [str(each) for each in kept] == [page.project_id]


# Scenario: Slides are edited while their pictures are made
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_text_is_saved_while_its_picture_is_made(
    studio: Studio, company: str | None
) -> None:
    page = await _starting(studio, company)
    assert (page.seen["running"], _pictures(page)) == (False, "starting")
    assert (await page.put(titled(3))).status_code == 200

    state = studio.still.states[page.project_id]
    state["current_phase"] = PHASE_DESIGN
    await page.load()
    assert (page.seen["running"], _pictures(page)) == (False, "making")
    assert _heading(page) == HEADING
    assert (await page.put(titled(4, "Outro título"))).status_code == 200


# Scenario: Slides are edited while their pictures are drawn by the design's approval
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("decided_at", [PHASE_CONTENT, PHASE_DESIGN])
async def test_a_text_is_saved_after_the_workflow_reached_the_pictures(
    studio: Studio, company: str | None, decided_at: str
) -> None:
    page = await _starting(studio, company)
    await _change(page, current_phase=decided_at, phase_status=_BUSY)
    studio.still.states[page.project_id]["current_phase"] = PHASE_IMAGES
    await page.load()
    assert (page.seen["running"], _pictures(page)) == (False, "making")

    assert (await page.put(titled(3))).status_code == 200

    reloaded = await studio.other_person(page, company)
    assert _heading(reloaded) == HEADING
    assert reloaded.seen["running"] is False


# Scenario: A run that may write the slides is waited for
@pytest.mark.parametrize("parked", [True, False])
async def test_a_run_that_may_write_the_texts_is_waited_for(
    studio: Studio, *, parked: bool
) -> None:
    page = await _starting(studio, TEST_COMPANY)
    if parked:
        async with get_session_maker()() as session:
            await session.execute(
                update(GenerationRunModel).values(
                    payload={"project_id": page.project_id, "action": "revise"}
                )
            )
            await session.commit()
    else:
        studio.still.states[page.project_id].pop(STATE_FIELD_CONTENT_ARTIFACTS_PARKED)
    assert (await page.load())["running"] is True
    refused = await page.put(titled(3))
    assert refused.status_code == 409
    assert refused.json()["detail"] == "resume_already_in_progress"


# Scenario: The change is refused when the slides were rewritten meanwhile
async def test_a_save_survives_the_step_to_the_pictures(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_DESIGN)

    async def goes_on(*_checked: object) -> None:
        studio.still.states[page.project_id]["current_phase"] = PHASE_IMAGES
        await _change(page, phase_status=_BUSY, lock_version=9)

    monkeypatch.setattr(slide_editor, "_refuse_unfit", goes_on)
    saved = await page.put(titled(3))
    assert saved.status_code == 200, saved.text
    assert _heading(page) == HEADING


# Scenario: The voice score held the texts
async def test_held_texts_are_judged_again_when_another_is_edited(
    studio: Studio,
) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    state = studio.still.states[page.project_id]
    state["persona_scores"] = {"slide_3": {"overall": 41}}
    refused = await _ask(page)
    assert refused.json()["detail"]["code"] == "voice_score_too_low"
    assert await _runs(page) == []

    await page.put(titled(2))
    asked = await _ask(page)

    assert asked.json() == {"outcome": "checking_voice"}
    (run,) = await _runs(page)
    assert run["action"] == "revise"
    assert cast(Json, run["structured_feedback"])["edited_localized_slides"]


# Scenario: A person rewrote the text the voice score held
async def test_a_rewritten_text_starts_the_pictures(studio: Studio) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    state = studio.still.states[page.project_id]
    state["persona_scores"] = {"slide_3": {"overall": 41}}

    await page.put(titled(3))
    asked = await _ask(page)

    assert asked.json() == {"outcome": "started"}
    (run,) = await _runs(page)
    assert run["action"] == "approve"
    assert cast(Json, run["structured_feedback"])["edited_localized_slides"]


# Scenario: There is one approval
async def test_the_approval_of_the_pictures_ends_the_editing(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    await page.approve_all()
    done = await page.finish()
    assert done.json() == {"outcome": "review_continues"}
    studio.still.states[page.project_id]["phase_status"] = _BUSY
    await page.load()
    assert (page.seen["running"], _pictures(page)) == (True, "ready")
    refused = await page.put({"index": 3})
    assert refused.status_code == 409


# Scenario: The pictures are asked for twice
async def test_pictures_are_asked_for_once(studio: Studio) -> None:
    page = await _starting(studio, TEST_COMPANY)
    again = await _ask(page)
    assert again.json()["detail"]["code"] == "pictures_already_started"
    ready = await studio.page(TEST_COMPANY)
    assert (await _ask(ready)).json()["detail"]["code"] == "pictures_already_started"
    finished = await studio.page(TEST_COMPANY, finished=True)
    assert (await _ask(finished)).status_code == 422
    assert len(await _runs(page)) == 1


# Scenario: Someone else changed the draft
async def test_an_older_draft_starts_nothing(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_CONTENT)
    other = await studio.other_person(page, TEST_COMPANY)
    assert (await other.put(titled(3))).status_code == 200
    refused = await _ask(page)
    assert refused.status_code == 409
    assert refused.json()["detail"] == "slide_draft_changed"
    assert await _runs(page) == []


async def test_another_studio_cannot_ask(studio: Studio) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    page.headers = signed_in(await company_user(TEST_COMPANY))
    assert (await _ask(page)).status_code == 404


# Scenario: A slide without its picture cannot be approved
async def test_a_slide_waits_for_its_picture(studio: Studio) -> None:
    page = await studio.page(None)
    (studio.folder / "images" / "slide_3.jpg").unlink()

    refused = await page.put({"index": 3, "approved": True})

    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert (detail["code"], detail["slide_index"]) == ("waiting_for_pictures", 3)
    assert (await page.put({"index": 4, "approved": True})).status_code == 200
    plain = {"index": 3, "approved": True, "look": _FLAT}
    approved = await page.put(plain)
    assert approved.status_code == 200, approved.text


# Scenario: A picture that is drawn again is shown
async def test_a_new_picture_has_another_address(studio: Studio) -> None:
    page = await studio.page(None)
    picture = studio.folder / "images" / "slide_3.jpg"

    async def drawn() -> str:
        answer = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
        return str(answer.json()["page"])

    before = await drawn()
    assert await drawn() == before
    os.utime(picture, ns=(1, 1))
    assert "/files/images/slide_3.jpg?v=1" in await drawn()


# Scenario: There is one approval
@pytest.mark.parametrize(
    ("phase", "status"), [(PHASE_CONTENT, None), (PHASE_IMAGES, _BUSY)]
)
async def test_nothing_is_finished_before_the_pictures(
    studio: Studio, phase: str, status: str | None
) -> None:
    page = await studio.page(TEST_COMPANY, phase=phase)
    if status:
        studio.still.states[page.project_id]["phase_status"] = status
    await page.approve_all()
    refused = await page.finish()
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "waiting_for_pictures"
    assert await _runs(page) == []


# Scenario: The editor shows where the pictures are
# Scenario: The slides with a low voice score are named
async def test_the_editor_says_where_the_pictures_are(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_CONTENT)
    assert _pictures(page) == "asked"
    studio.still.states[page.project_id]["persona_scores"] = {
        "slide_1": {"overall": 90.0},
        "slide_3": {"overall": 41.0},
        "slide_4": {"overall": 6.8},
    }
    stop = {
        "stop_reason": "voice_score",
        "stop_detail": "41",
        "stop_phase": PHASE_CONTENT,
    }
    async with get_session_maker()() as session:
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        session.add(
            CarouselPictureStartModel(
                project_id=page.project_id,
                is_on=True,
                set_at=datetime.now(UTC),
                stop_version=project.lock_version,
                **stop,
            )
        )
        await session.commit()
    assert (await page.load())["pictures"] == {
        "state": "held",
        "reason": "voice_score",
        "detail": "41",
        "low_voice": [
            {"slide_index": 3, "score": 41},
            {"slide_index": 4, "score": 68},
        ],
    }
    async with get_session_maker()() as session:
        await session.execute(delete(CarouselPictureStartModel))
        await session.commit()
    await _change(page, phase_status="failed")
    assert (await page.load())["pictures"] == {
        "state": "failed",
        "reason": None,
        "detail": "",
        "low_voice": [],
    }
    ready = await studio.page(TEST_COMPANY)
    assert _pictures(ready) == "ready"
    finished = await studio.page(TEST_COMPANY, finished=True)
    assert finished.seen["pictures"] is None


# Scenario: The pictures start by themselves
async def test_a_new_carousel_is_marked(client: AsyncClient, companies: None) -> None:
    body = {
        "topic": "Quem recebe",
        "audience": "Adultos",
        "niche": "Geral",
        "content_mode": "educational",
    }
    headers = signed_in(await company_user(TEST_COMPANY))
    made = await client.post("/api/carousels", json=body, headers=headers)
    assert made.status_code == 201, made.text
    async with get_session_maker()() as session:
        marked = await session.get(CarouselPictureStartModel, made.json()["id"])
        assert marked is not None
        assert marked.is_on is True


# Scenario: Too many requests say how long to wait
async def test_a_refused_request_says_when_to_ask_again(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, phase=PHASE_CONTENT)
    answers = [await _ask(page) for _again in range(40)]
    refused = answers[-1]
    assert refused.status_code == 429
    seconds = refused.json()["details"]["retry_after"]
    assert refused.headers["retry-after"] == str(seconds)
    assert seconds >= 60
