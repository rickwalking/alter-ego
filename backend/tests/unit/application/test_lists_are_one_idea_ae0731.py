"""The reviewer is told which slides are lists, and that a list is one idea.

Gherkin: tests/features/lists_are_one_idea_ae0731.feature
"""

from __future__ import annotations

import json
import re
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_rubric_judge import CarouselRubricJudge
from rag_backend.application.services.carousel.final_review_scores import _SavedDeck
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubric,
    EarlierCriterion,
    EarlierReview,
    RubricJudgeRequest,
)
from tests.support.etiqueta_deck import etiqueta_project, reference_slides
from tests.support.insurance_deployment import serve_insurance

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
_ONE_IDEA = "The list under its heading is one idea"
_LET_GO = "a list has too many points or ideas is let go"


@pytest.fixture
def deck(monkeypatch: pytest.MonkeyPatch) -> _SavedDeck:
    serve_insurance(monkeypatch)
    records: list[dict[str, object]] = [
        {
            "slide_index": each.slide_number,
            "slide_type": each.slide_type,
            "visual": each.visual,
            "presentation_pt": {
                "heading": each.heading,
                "body": each.body,
                "summary_points": each.summary_points,
            },
        }
        for each in reference_slides()
    ]
    return _SavedDeck(etiqueta_project(), _RUBRIC, records)


# Scenario: The reviewer is told which slides are lists
def test_lists_are_marked_with_their_points(deck: _SavedDeck) -> None:
    marked = {
        int(number): int(points or 0)
        for number, points in re.findall(
            r"^Slide (\d+)(?: \(list of (\d) points\))?: ", deck.text, re.MULTILINE
        )
    }
    assert marked == {
        each.slide_number: len(each.summary_points or []) for each in reference_slides()
    }
    assert any(marked.values())
    assert not all(marked.values())


# Scenario: Marking a list does not make a slide a changed one
def test_the_mark_is_not_a_word_of_the_slide(deck: _SavedDeck) -> None:
    assert "(list of" in deck.text
    assert "(list of" not in str(deck.round_text.slides)


async def _prompt(earlier: EarlierReview | None) -> str:
    answer = json.dumps({"criteria": [{"id": "clarity", "score": 60}]})
    llm = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content=answer)))
    request = RubricJudgeRequest(
        _RUBRIC, "Slide 1: Oi", names_slides=True, earlier=earlier
    )
    await CarouselRubricJudge(llm).score(request)
    return str(llm.ainvoke.await_args.args[0][0].content)


# Scenario: The number of points is no fault
async def test_a_list_is_one_idea() -> None:
    prompt = await _prompt(None)
    assert _ONE_IDEA in prompt
    assert "Quote those words." in prompt
    assert _LET_GO not in prompt


# Scenario: A later review lets go of a comment about too many points
async def test_a_later_review_lets_go_of_too_many_points() -> None:
    said = EarlierCriterion("clarity", 60, False, "Mais de uma ideia.", (2,))
    prompt = await _prompt(EarlierReview((said,), frozenset()))
    assert _ONE_IDEA in prompt
    assert _LET_GO in prompt
