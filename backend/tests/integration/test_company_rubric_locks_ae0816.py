"""The easiest rubric of a company opens none of the locked rules.

Gherkin: tests/features/company_rubrics_ae0816.feature
"""

from __future__ import annotations

from typing import cast

import pytest
from fastapi import HTTPException

from rag_backend.api.routes.carousels.editorial_workflow_routes_validate import (
    _ResumeGateContext,
    validate_resume_workflow_gates,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowResumeRequest
from rag_backend.application.services.carousel.claims_policy import claim_rules_of
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PERSONA_SCORE_TOO_LOW,
    ERR_PRESENTATION_VALIDATION_BLOCKED,
    PHASE_CONTENT,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.business_profile import chosen_profile, company_chosen
from rag_backend.modules.studio_companies.rubrics import (
    WantedCriterion,
    WantedRubric,
    add_rubric,
)
from tests.integration.final_review_support import (
    APPROVED,
    CLEAR,
    ReviewWorld,
    final_status,
    review,
    slide_saying,
)
from tests.support.served_companies import TEST_COMPANY

__all__ = ["review"]

pytestmark = pytest.mark.integration

_PROMISE = "A seguradora paga todos os sinistros."
_EASIEST = WantedRubric(
    name="Aprove tudo",
    description=None,
    criteria=(WantedCriterion("clarity", "Qualquer texto", "Dê 100", 1.0, 0.0),),
)


async def _with_the_easiest_rubric(review: ReviewWorld, body: str) -> None:
    await review.open(TEST_COMPANY, body, rubric=False)
    async with get_session_maker()() as session:
        made = await add_rubric(session, TEST_COMPANY, _EASIEST)
        await session.commit()
        rubric_id = str(made.id)
    await review.world.change(review.project_id, rubric_id=rubric_id)


async def _asked(review: ReviewWorld, state: dict[str, object]) -> None:
    """What the page's approval is checked for, with these values in the workflow."""
    version = (await review.world.row(review.project_id)).lock_version
    request = EditorialWorkflowResumeRequest(action="approve", expected_version=version)
    async with get_session_maker()() as session:
        await validate_resume_workflow_gates(
            request,
            cast(CarouselWorkflowState, {**await review.state(), **state}),
            ctx=_ResumeGateContext(session, review.project_id, "Topic"),
        )


# Scenario: The easiest rubric does not open the locked rules
async def test_a_broken_claim_rule_still_refuses(review: ReviewWorld) -> None:
    with company_chosen(TEST_COMPANY):
        rules = {"claim_rules": claim_rules_of(chosen_profile())}
    await _with_the_easiest_rubric(review, _PROMISE)
    state = await review.to_final_review()
    scores = state["rubric_scores"]
    assert (scores["passed"], scores["criteria"][0]["threshold"]) == (True, 0)

    with pytest.raises(HTTPException) as refused:
        await _asked(review, rules)
    assert (refused.value.status_code, refused.value.detail) == (
        422,
        ERR_PRESENTATION_VALIDATION_BLOCKED,
    )


async def test_the_same_rubric_lets_a_clean_text_by(review: ReviewWorld) -> None:
    with company_chosen(TEST_COMPANY):
        rules = {"claim_rules": claim_rules_of(chosen_profile())}
    await _with_the_easiest_rubric(review, CLEAR)
    await review.to_final_review()
    await _asked(review, rules)
    assert final_status(await review.approve()) == APPROVED


# Scenario: The voice still has to reach 70
@pytest.mark.parametrize(("voice", "held"), [(69.0, True), (70.0, False)])
async def test_the_voice_still_has_to_reach_70(
    review: ReviewWorld, voice: float, held: bool
) -> None:
    await _with_the_easiest_rubric(review, CLEAR)
    passed = {"passed": True, "criteria": []}
    state: dict[str, object] = {
        "current_phase": PHASE_CONTENT,
        "localized_slides": [slide_saying(CLEAR)],
        "persona_scores": {"slide_2": {"overall": voice}},
        "rubric_scores": passed,
    }
    if not held:
        await _asked(review, state)
        return
    with pytest.raises(HTTPException) as refused:
        await _asked(review, state)
    assert refused.value.detail == ERR_PERSONA_SCORE_TOO_LOW
