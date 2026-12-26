"""A company's final review ends: it goes on from the last one, and a person may end it.

Gherkin: tests/features/final_review_rounds_ae0724.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from rag_backend.application.services.workflow_event_service import WorkflowEventService
from rag_backend.domain.constants.carousel_rubric import ERR_RUBRIC_SCORE_TOO_LOW
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PRESENTATION_VALIDATION_BLOCKED,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import WorkflowAuditLogModel
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from tests.integration.dashboard_autopilot_support import ME
from tests.integration.final_review_support import (
    CLEAR,
    UNCLEAR,
    ReviewWorld,
    review,
)
from tests.support.claim_rules import insurer_state
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

__all__ = ["review"]

_REASON = "The broker checked it against the policy."


async def _failed_twice(review: ReviewWorld, company: str = TEST_COMPANY) -> None:
    await review.open(company)
    await review.to_final_review()
    await review.approve(f"{UNCLEAR} Sempre.")


async def _refusal(review: ReviewWorld, reason: str = "") -> object:
    with pytest.raises(HTTPException) as refused:
        await review.ask(reason=reason)
    assert refused.value.status_code == 422
    return refused.value.detail


async def _audited(project_id: str) -> list[object]:
    async with get_session_maker()() as session:
        rows = await session.scalars(
            select(WorkflowAuditLogModel.payload).where(
                WorkflowAuditLogModel.aggregate_id == project_id
            )
        )
        return [row["approved_with"] for row in rows if "approved_with" in row]


# Scenario: The reviewer goes on from its last review
# Scenario: A reason is refused before two rounds failed
async def test_the_second_review_reads_the_first(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY)
    scores = (await review.to_final_review())["rubric_scores"]
    assert (scores["failed_rounds"], scores["person_may_approve"]) == (1, False)
    assert await _refusal(review, _REASON) == ERR_RUBRIC_SCORE_TOO_LOW
    assert (await review.approve(reason=_REASON))["phase_status"] == "awaiting_human"

    held = await review.approve(f"{UNCLEAR} Sempre.")
    first, second = review.judge.read
    assert first.earlier is None
    assert second.earlier is not None
    assert second.earlier.changed == {2}
    assert [each.slides for each in second.earlier.criteria] == [(2,)]
    assert held["rubric_scores"]["failed_rounds"] == 2
    assert held["rubric_scores"]["person_may_approve"] is True


# Scenario: After two failed rounds a person approves with a written reason
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_person_approves_with_a_reason(
    review: ReviewWorld, company: str
) -> None:
    await _failed_twice(review, company)
    await review.ask(reason=_REASON)
    review.world.service._events = WorkflowEventService(AsyncMock())
    state = await review.approve(reason=_REASON)

    assert (state["phase_status"], state["workflow_status"]) == (
        "approved",
        "approved_for_publish",
    )
    assert len(review.judge.read) == 2
    after = await review.state()
    assert after["final_review_rounds"]["failed"] == 0
    record = after["rubric_scores"]["approved_with"]
    assert (record["reason"], record["reviewer_id"]) == (_REASON, ME)
    assert record["approved_at"]
    [low] = record["below_minimum"]
    assert (low["id"], low["score"], low["threshold"]) == ("clarity", 60, 70)
    assert await _audited(review.project_id) == [record]


# Scenario: After two failed rounds an approval without a reason still waits
async def test_without_a_reason_the_approval_waits(review: ReviewWorld) -> None:
    await _failed_twice(review)
    assert await _refusal(review) == ERR_RUBRIC_SCORE_TOO_LOW
    assert await _refusal(review, "short") == ERR_RUBRIC_SCORE_TOO_LOW
    assert (await review.approve())["phase_status"] == "awaiting_human"
    held = await review.publish_approval(f"{UNCLEAR} Sempre.")
    assert held is not ResumeStatus.APPLIED
    assert await _audited(review.project_id) == []


# Scenario: The reason counts only for the text that was scored
async def test_a_reason_does_not_cover_another_text(review: ReviewWorld) -> None:
    await _failed_twice(review)
    state = await review.approve(f"{UNCLEAR} Nunca.", _REASON)
    assert state["phase_status"] == "awaiting_human"
    assert len(review.judge.read) == 3
    assert "approved_with" not in state["rubric_scores"]

    approved = await review.approve(CLEAR, _REASON)
    assert approved["workflow_status"] == "approved_for_publish"
    assert "approved_with" not in approved["rubric_scores"]


# Scenario: No reason gets past the legal rules
async def test_the_claim_rules_take_no_reason(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY)
    await review.to_final_review()
    held = await review.approve(f"{UNCLEAR} Só 37% das famílias sabem.")
    assert held["rubric_scores"]["person_may_approve"] is True
    assert await review.world.service.patch_parked_checkpoint(
        review.project_id, insurer_state()
    )

    assert await _refusal(review, _REASON) == ERR_PRESENTATION_VALIDATION_BLOCKED
    with pytest.raises(ValueError, match=ERR_PRESENTATION_VALIDATION_BLOCKED):
        await review.approve(reason=_REASON)
    assert (await review.state())["workflow_status"] != "approved_for_publish"
    assert await _audited(review.project_id) == []
