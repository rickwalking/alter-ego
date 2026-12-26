"""The rounds of a final review, and the reason that comes with an approval.

Gherkin: tests/features/final_review_rounds_ae0724.feature
"""

from __future__ import annotations

import pytest

from rag_backend.agents.carousel_review_updates import review_updates_from_response
from rag_backend.application.services.carousel.final_review_rounds import (
    ScoredText,
    after_round,
    earlier_review,
    takes_reason,
    with_rounds,
)
from rag_backend.domain.models.carousel_rubric import CarouselRubric

_RUBRIC = CarouselRubric("r", "QA", (), 1)
_REASON = "The broker checked it."


def _scores(text: str, *, passed: bool) -> dict[str, object]:
    row = {"id": "clarity", "score": 60, "passed": passed, "slides": [2], "name": "C"}
    return {"content_hash": text, "criteria": [row]}


def _after(state: dict[str, object], text: str, *, passed: bool) -> dict[str, object]:
    scored = ScoredText(_RUBRIC, {1: "same", 2: text})
    rounds = after_round(state, scored, _scores(text, passed=passed))
    return {"final_review_rounds": rounds}


def test_failed_rounds_are_counted_in_a_row() -> None:
    state: dict[str, object] = {}
    counts = []
    for text, passed in (("a", False), ("a", False), ("b", False), ("c", True)):
        state = _after(state, text, passed=passed)
        rounds = state["final_review_rounds"]
        assert isinstance(rounds, dict)
        counts.append(rounds["failed"])
    assert counts == [1, 1, 2, 0]


# Scenario: The reviewer goes on from its last review
def test_the_changed_slides_are_known() -> None:
    state = _after({}, "a", passed=False)
    text = ScoredText(_RUBRIC, {1: "same", 2: "b", 3: "added"})
    earlier = earlier_review(state, text)
    assert earlier is not None
    assert earlier.changed == {2, 3}
    [row] = earlier.criteria
    assert (row.criterion_id, row.score, row.passed) == ("clarity", 60, False)
    assert row.slides == (2,)
    assert earlier_review({}, text) is None


def test_another_rubric_starts_again() -> None:
    state = _after({}, "a", passed=False)
    newer = ScoredText(CarouselRubric("r", "QA", (), 2), {2: "b"})
    assert earlier_review(state, newer) is None
    assert after_round(state, newer, _scores("b", passed=False))["failed"] == 1


@pytest.mark.parametrize(
    ("failed", "reason", "enough"),
    [(1, _REASON, False), (2, _REASON, True), (2, "  short   ", False), (3, "", False)],
)
def test_when_a_reason_is_enough(failed: int, reason: str, enough: bool) -> None:
    assert takes_reason(with_rounds({}, {"failed": failed}), reason) is enough
    assert not takes_reason({}, reason)


# Scenario: The autopilot cannot give a reason
@pytest.mark.parametrize(
    ("source", "phase", "kept"),
    [
        (None, "final_review", True),
        ("autopilot", "final_review", False),
        (None, "images", False),
    ],
)
def test_only_a_person_gives_a_reason(
    source: str | None, phase: str, kept: bool
) -> None:
    review: dict[str, object] = {
        "action": "approve",
        "reviewer_id": "me",
        "structured_feedback": {"approval_reason": _REASON, "feedback_source": source},
    }
    given = review_updates_from_response(review, state={}, phase=phase)
    expected = {"reason": _REASON, "reviewer_id": "me"} if kept else None
    assert given.get("approval_given") == expected
