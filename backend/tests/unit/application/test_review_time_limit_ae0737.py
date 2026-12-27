"""How long a review that reads the sources may take."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel import carousel_rubric_step
from rag_backend.application.services.carousel.carousel_rubric_step import (
    CarouselRubricStep,
    RubricScoreInput,
)
from rag_backend.domain.constants.carousel_rubric import (
    RUBRIC_SOURCED_JUDGE_TIMEOUT_SECONDS,
)
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubric,
    CarouselRubricEvaluation,
    RubricJudgeRequest,
)
from rag_backend.infrastructure.config.llm_routing_constants import (
    LLM_ROLE_REASONING,
)
from rag_backend.infrastructure.external.chat_model_factory import role_timeout


pytestmark = pytest.mark.unit


class _SilentJudge:
    async def score(self, request: RubricJudgeRequest) -> CarouselRubricEvaluation:
        del request
        await asyncio.sleep(30)
        raise AssertionError


# Scenario: The review outlasts its slowest model
def test_the_limit_is_longer_than_one_models_own_time() -> None:
    assert role_timeout(LLM_ROLE_REASONING) < RUBRIC_SOURCED_JUDGE_TIMEOUT_SECONDS


# Scenario: A review that never answers ends
async def test_a_silent_review_with_sources_ends(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        carousel_rubric_step, "RUBRIC_SOURCED_JUDGE_TIMEOUT_SECONDS", 0.01
    )
    step = CarouselRubricStep(db=AsyncMock(), judge=_SilentJudge())
    request = RubricScoreInput(
        project_id="p",
        rubric=CarouselRubric(id="r", name="R", criteria=()),
        slide_drafts=[{"slide_index": 1, "draft_text": "Texto"}],
        regenerated=True,
        passages="Slide 1: source",
    )
    assert await step.score(request) == {}
