"""The judge names the slides that lower a score, only when it is asked to.

Gherkin: tests/features/final_score_hold_ae0705.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_rubric_judge import (
    CarouselRubricJudge,
    parse_judge_answer,
)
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


def _answer(slides: object) -> str:
    return json.dumps({"criteria": [{"id": "clarity", "score": 60, "slides": slides}]})


# Scenario: The final review shows the scores of the saved text
@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ([5, 3, 3], (3, 5)),
        ([], ()),
        (None, ()),
        ("3", ()),
        ([0, -1, True, "2", 4.0, 7], (7,)),
    ],
)
def test_only_slide_numbers_are_kept(given: object, kept: tuple[int, ...]) -> None:
    [answer], _feedback = parse_judge_answer(_answer(given))
    assert answer.slides == kept


@pytest.mark.parametrize("passages", ["", "Slide 1 (art. 115): Metade."])
async def test_the_final_text_is_judged_by_slide(passages: str) -> None:
    llm = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content=_answer([3]))))
    evaluation = await CarouselRubricJudge(llm).score(
        RubricJudgeRequest(_RUBRIC, "Slide 1: Oi", passages=passages, names_slides=True)
    )
    prompt = llm.ainvoke.await_args.args[0][0].content
    assert '"slides": [<slide number>]' in prompt
    assert ("SOURCE PASSAGES" in prompt) is bool(passages)
    assert "Slide 1: Oi" in prompt
    [scored] = evaluation.to_state()["criteria"]
    assert scored["slides"] == [3]


async def test_the_drafts_are_judged_as_before() -> None:
    answer = json.dumps({"criteria": [{"id": "clarity", "score": 60}]})
    llm = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content=answer)))
    evaluation = await CarouselRubricJudge(llm).score(
        RubricJudgeRequest(_RUBRIC, "Slide 1: Oi")
    )
    assert "slide number" not in llm.ainvoke.await_args.args[0][0].content
    [scored] = evaluation.to_state()["criteria"]
    assert "slides" not in scored


# Scenario: The reviewer goes on from its last review
async def test_a_later_review_reads_the_earlier_one() -> None:
    llm = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content=_answer([3]))))
    earlier = EarlierReview(
        (EarlierCriterion("clarity", 60, False, "Encurte.", (2, 3)),), frozenset({3, 1})
    )
    await CarouselRubricJudge(llm).score(
        RubricJudgeRequest(_RUBRIC, "Slide 1: Oi", names_slides=True, earlier=earlier)
    )
    prompt = llm.ainvoke.await_args.args[0][0].content
    assert "Slides that changed since: 1, 3." in prompt
    assert (
        "- id: clarity | score 60 | below its minimum | slides 2, 3 | Encurte."
        in prompt
    )
    assert '"slides": [<slide number>]' in prompt
