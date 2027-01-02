"""Other texts are asked for while the pictures are reviewed.

Gherkin: tests/features/replies_and_requests_ae0826.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from tests.integration.test_review_sends_back_ae0820 import (
    REWRITTEN,
    WAITS,
    SentBack,
    sent,
    world,
)
from tests.support.slide_editor_pages import HEADING, STUDIOS, Json, titled

__all__ = ["sent", "world"]

pytestmark = pytest.mark.integration


# Scenario: The texts are changed while the pictures are reviewed
@pytest.mark.parametrize("sent", STUDIOS, indirect=True)
async def test_other_texts_while_the_pictures_are_ready(sent: SentBack) -> None:
    assert await sent.place() == (PHASE_IMAGES, WAITS)
    assert (await sent.page.put(titled(4))).status_code == 200

    await sent.asks_for_other_texts()

    state = await sent.world.service.get_workflow_state(sent.project_id)
    assert state is not None
    assert state["revision_count"].get(PHASE_CONTENT) == 1
    assert not state["revision_count"].get(PHASE_IMAGES)
    assert PHASE_IMAGES not in cast(Json, state.get("round_answers") or {})
    seen = await sent.page.load()
    assert seen["stage"] == "review"

    await sent.works()
    assert await sent.place() == (PHASE_IMAGES, WAITS)
    await sent.page.load()
    await sent.finishes()
    assert await sent.place() == (PHASE_FINAL_REVIEW, WAITS)
    assert (await sent.headings())[2] == REWRITTEN


async def test_the_edits_go_along_to_the_writer(
    sent: SentBack, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (await sent.page.put(titled(4))).status_code == 200
    given: list[Json] = []
    write = sent.world.writer.write

    async def _reads(state: Json) -> dict[str, object]:
        if state.get("current_phase") == PHASE_CONTENT:
            given.extend(cast(list[Json], state["localized_slides"]))
        return await write(state)

    monkeypatch.setattr(sent.world.writer, "write", _reads)
    await sent.asks_for_other_texts()
    assert cast(Json, given[3]["presentation_pt"])["heading"] == HEADING


# Scenario: The pictures go back to the texts only
async def test_the_pictures_do_not_go_back_to_the_research(sent: SentBack) -> None:
    row = await sent.world.row(sent.project_id)
    answer = await sent.client.post(
        f"/api/carousels/{sent.project_id}/workflow/resume",
        json={
            "action": "revise",
            "feedback": "Outra pesquisa",
            "expected_version": row.lock_version,
            "structured_feedback": {"target_phase": "research"},
        },
        headers=sent.page.headers,
    )
    assert answer.status_code == 422
    assert answer.json()["detail"] == "send_back_target_phase_not_allowed"
