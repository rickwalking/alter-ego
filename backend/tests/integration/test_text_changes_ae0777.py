"""A wish about the texts takes along what was changed in the slide editor, over HTTP.

Gherkin: tests/features/text_changes_ae0777.feature
"""

from __future__ import annotations

from typing import cast

import pytest
from httpx import Response
from sqlalchemy import select

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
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

_EDITS = "edited_localized_slides"


async def _ask(page: Page, **sent: object) -> Response:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        version = row.lock_version
    return await page.client.post(
        f"/api/carousels/{page.project_id}/workflow/resume",
        json={
            "action": "revise",
            "feedback": "Uma pergunta nova no slide 7",
            "expected_version": version,
            **sent,
        },
        headers=page.headers,
    )


async def _queued(page: Page) -> Json:
    own = GenerationRunModel.carousel_project_id == page.project_id
    async with get_session_maker()() as session:
        (payload,) = await session.scalars(
            select(GenerationRunModel.payload).where(own)
        )
    return dict(payload)


def _slides(payload: Json) -> list[dict[str, Json]]:
    feedback = cast(Json, payload["structured_feedback"])
    return cast(list[dict[str, Json]], feedback[_EDITS])


# Scenario: Changes made by hand are taken along
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize(
    ("phase", "sent"),
    [
        (PHASE_CONTENT, {}),
        (PHASE_DESIGN, {"structured_feedback": {"target_phase": PHASE_CONTENT}}),
    ],
)
async def test_the_wish_starts_from_the_saved_edits(
    studio: Studio, company: str | None, phase: str, sent: Json
) -> None:
    page = await studio.page(company, phase=phase)
    assert (await page.put(titled(3))).status_code == 200

    answer = await _ask(page, **sent)

    assert answer.status_code == 202, answer.text
    payload = await _queued(page)
    assert payload["feedback"] == "Uma pergunta nova no slide 7"
    (slide,) = _slides(payload)
    assert (slide["slide_index"], slide["presentation_pt"]["heading"]) == (3, HEADING)
    target = cast(Json, payload["structured_feedback"]).get("target_phase")
    assert target == (PHASE_CONTENT if sent else None)


async def test_without_edits_nothing_is_added(studio: Studio) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    assert (await _ask(page)).status_code == 202
    assert not (await _queued(page)).get("structured_feedback")


# Scenario: Fixes sent with the request are used as sent
async def test_slides_sent_along_win(studio: Studio) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    state = studio.still.states[page.project_id]
    stored = cast(list[dict[str, Json]], state["localized_slides"])[3]
    sent = {
        "slide_index": 4,
        "slide_type": stored["slide_type"],
        "presentation_pt": {**stored["presentation_pt"], "heading": "Enviado agora"},
        "presentation_en": stored["presentation_en"],
    }
    assert (await page.put(titled(3))).status_code == 200
    answer = await _ask(page, structured_feedback={_EDITS: [sent]})
    assert answer.status_code == 202, answer.text
    (slide,) = _slides(await _queued(page))
    assert slide["slide_index"] == 4
