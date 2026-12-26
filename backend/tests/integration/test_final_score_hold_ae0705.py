"""A company's final approval waits for the scores of its saved text.

Gherkin: tests/features/final_score_hold_ae0705.feature
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from rag_backend.domain.constants.carousel_rubric import (
    ERR_RUBRIC_SCORE_TOO_LOW,
    STATE_KEY_NOT_SCORED,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
)
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from tests.integration.final_review_support import (
    APPROVED,
    CLEAR,
    UNCLEAR,
    ReviewWorld,
    final_status,
    review,
)
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

__all__ = ["review"]


# Scenario: The final review shows the scores of the saved text
# Scenario: A score below its minimum holds the final approval
# Scenario: A company added later has the hold
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_low_score_of_the_saved_text_holds_the_approval(
    review: ReviewWorld, company: str
) -> None:
    await review.open(company)
    scores = (await review.to_final_review())["rubric_scores"]

    [read] = review.judge.read
    assert read.names_slides
    assert read.content == f"Slide 2: Quem recebe\n{UNCLEAR}"
    [clarity] = scores["criteria"]
    assert (clarity["score"], clarity["threshold"], clarity["slides"]) == (60, 70, [2])
    with pytest.raises(HTTPException) as refused:
        await review.ask()
    assert (refused.value.status_code, refused.value.detail) == (
        422,
        ERR_RUBRIC_SCORE_TOO_LOW,
    )
    assert final_status(await review.approve()) != APPROVED
    assert len(review.judge.read) == 1


# Scenario: A text changed at the final review is scored before the approval counts
async def test_a_changed_text_is_scored_and_then_approved(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY)
    await review.to_final_review()
    await review.ask(CLEAR)

    held = await review.approve(f"{UNCLEAR} Sempre.")
    assert held["phase_status"] == "awaiting_human"
    assert held["current_phase"] == PHASE_FINAL_REVIEW
    assert held["workflow_status"] == "draft"
    assert len(review.judge.read) == 2
    row = await review.world.row(review.project_id)
    assert (row.current_phase, row.phase_status) == (
        PHASE_FINAL_REVIEW,
        "awaiting_human",
    )

    assert final_status(await review.approve(CLEAR)) == APPROVED
    assert review.judge.read[-1].content.endswith(CLEAR)
    assert (await review.state())["rubric_scores"]["passed"] is True


# Scenario: Nothing is published on an approval the scores held
async def test_a_publish_does_not_take_a_held_approval_for_one(
    review: ReviewWorld,
) -> None:
    await review.open(TEST_COMPANY, CLEAR)
    await review.to_final_review()

    assert await review.publish_approval(UNCLEAR) is ResumeStatus.REVIEW_HELD
    assert (await review.state())["workflow_status"] != "approved_for_publish"
    assert await review.publish_approval(CLEAR) is ResumeStatus.APPLIED
    assert final_status(await review.state()) == APPROVED


# Scenario: The same text is not scored twice
async def test_the_same_text_is_scored_once(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY, CLEAR)
    await review.to_final_review()
    await review.ask()
    assert final_status(await review.approve()) == APPROVED
    assert len(review.judge.read) == 1


# Scenario: A carousel that could not be scored waits
async def test_a_carousel_without_scores_waits(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY, CLEAR)
    review.judge.fails = True
    state = await review.to_final_review()
    assert state["rubric_scores"] == {STATE_KEY_NOT_SCORED: True}
    await review.ask()
    assert (await review.approve())["phase_status"] == "awaiting_human"
    assert len(review.judge.read) == 2

    review.judge.fails = False
    assert final_status(await review.approve()) == APPROVED


# Scenario: A company's carousel without a rubric is approved as before
# Scenario: A personal carousel is approved as before
@pytest.mark.parametrize(("company", "rubric"), [(TEST_COMPANY, False), (None, True)])
async def test_other_carousels_are_approved_as_before(
    review: ReviewWorld, company: str | None, rubric: bool
) -> None:
    await review.open(company, rubric=rubric)
    await review.to_final_review()
    await review.ask()
    assert final_status(await review.approve()) == APPROVED
    assert review.judge.read == []
