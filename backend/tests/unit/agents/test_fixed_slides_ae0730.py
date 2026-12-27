"""The reviewer is told that a person can only change words.

Gherkin: tests/features/fixed_slides_ae0730.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

from rag_backend.agents.carousel_rubric_judge import CarouselRubricJudge
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubric,
    EarlierCriterion,
    EarlierReview,
    RubricJudgeRequest,
)

_RUBRIC = CarouselRubric(
    id="r",
    name="QA",
    criteria=(
        {
            "id": "clarity",
            "name": "Clareza",
            "description": "Uma ideia por slide",
            "weight": 1.0,
            "evaluation_method": "ai_auto",
            "min_threshold": 0.7,
            "scoring_scale": "0-100",
            "prompt_template": "",
        },
    ),
)
_FIXED = "Never ask to split, join, add, remove or move slides."
_LET_GO = "asked for one of these changes is corrected when the slide is clear"


async def _prompt(*, final: bool, earlier: EarlierReview | None = None) -> str:
    answer = json.dumps({"criteria": [{"id": "clarity", "score": 60}]})
    llm = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content=answer)))
    await CarouselRubricJudge(llm).score(
        RubricJudgeRequest(_RUBRIC, "Slide 1: Oi", names_slides=final, earlier=earlier)
    )
    return str(llm.ainvoke.await_args.args[0][0].content)


# Scenario: The first review of the finished text knows the slides are fixed
async def test_the_first_review_asks_for_words_only() -> None:
    prompt = await _prompt(final=True)
    assert _FIXED in prompt
    assert _LET_GO not in prompt


# Scenario: A later review lets go of a comment that asked for a split
async def test_a_later_review_lets_go_of_a_split() -> None:
    asked = EarlierCriterion("clarity", 60, False, "Divida o slide 2.", (2,))
    prompt = await _prompt(final=True, earlier=EarlierReview((asked,), frozenset({2})))
    assert _FIXED in prompt
    assert _LET_GO in prompt
    assert "Divida o slide 2." in prompt


# Scenario: The drafts are scored as before
async def test_the_drafts_know_nothing_of_it() -> None:
    assert _FIXED not in await _prompt(final=False)
