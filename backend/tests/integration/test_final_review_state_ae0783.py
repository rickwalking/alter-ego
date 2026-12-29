"""The state of a finished carousel carries what the reviewer found.

Feature file: tests/features/final_review_checks_ae0783.feature
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from httpx import AsyncClient

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from tests.support.company_users import admin_headers
from tests.support.slide_editor import review_state, still_workflow, stored_deck

Json = dict[str, object]
ENGLISH_TITLE = "Impressing less could strengthen the relationship"


@pytest.fixture
def standing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, client: AsyncClient
) -> Standing:
    return Standing(monkeypatch, tmp_path, client)


class Standing:
    """A stored carousel whose workflow stands at a step of the test's choice."""

    def __init__(
        self, monkeypatch: pytest.MonkeyPatch, folder: Path, client: AsyncClient
    ) -> None:
        self.workflow = still_workflow(monkeypatch)
        self.folder = folder
        self.client = client

    async def state_at(self, phase: str) -> Json:
        project_id = await stored_deck(None, self.folder / "gone", finished=True)
        state = review_state(None, phase)
        slides = cast(list[Json], state["localized_slides"])
        cast(Json, slides[2]["presentation_pt"])["heading"] = ENGLISH_TITLE
        self.workflow.states[project_id] = state
        answer = await self.client.get(
            f"/api/carousels/{project_id}/workflow/state",
            headers=await admin_headers(),
        )
        assert answer.status_code == 200, answer.text
        return cast(Json, answer.json())


@pytest.mark.asyncio
async def test_the_state_has_the_points_and_what_was_not_checked(
    standing: Standing,
) -> None:
    """Scenario: The page gets the review with the state of the carousel"""
    review = cast(Json, (await standing.state_at(PHASE_FINAL_REVIEW))["final_review"])

    places = [
        (point["code"], point["slide_index"], point["severity"])
        for point in cast(list[Json], review["points"])
    ]
    assert places == [("wrong_language", 3, "warning")]
    assert review["not_checked"] == ["pictures"]


@pytest.mark.asyncio
async def test_no_review_before_the_last_step(standing: Standing) -> None:
    """Scenario: No review before the final step"""
    state = await standing.state_at(PHASE_IMAGES)

    assert state["current_phase"] == PHASE_IMAGES
    assert state["final_review"] is None
