"""A later review adds points only on slides that changed.

Gherkin: tests/features/final_review_rounds_ae0724.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.earlier_review import after_earlier_review
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubricEvaluation,
    CriterionScore,
    EarlierCriterion,
    EarlierReview,
)


def _review(
    score: int, slides: tuple[int, ...], *, others: int = 90
) -> CarouselRubricEvaluation:
    rows = (
        CriterionScore(
            "clarity", "Clareza", score, 70, score >= 70, "new", slides=slides
        ),
        CriterionScore("proof", "Fonte", others, 80, others >= 80, weight=3.0),
    )
    passed = all(row.passed for row in rows)
    return CarouselRubricEvaluation("r", "QA", 11, passed, rows, "all")


def _earlier(score: int, slides: tuple[int, ...], changed: set[int]) -> EarlierReview:
    row = EarlierCriterion("clarity", score, score >= 70, "old", slides)
    return EarlierReview((row,), frozenset(changed))


@pytest.mark.parametrize(
    ("before", "changed", "now", "expected"),
    [
        # Scenario: A new point on a slide that did not change is left out
        ((85, ()), {3}, (50, (5,)), (85, True, (), "old")),
        ((85, (6,)), {3}, (50, ()), (85, True, (6,), "old")),
        # Scenario: A new point on a slide that changed counts
        ((85, ()), {3}, (50, (3, 5)), (50, False, (3,), "new")),
        ((60, (2,)), {3}, (50, (3, 5)), (50, False, (3,), "new")),
        # Scenario: An earlier comment that still holds counts
        ((60, (2,)), {3}, (55, (2, 5)), (55, False, (2,), "new")),
        ((60, (2,)), {2}, (55, ()), (55, False, (2,), "new")),
        ((60, ()), {2}, (55, (5,)), (55, False, (5,), "new")),
        # Scenario: Corrected comments are enough
        ((60, (2,)), {2}, (55, (5,)), (70, True, (), "")),
        ((60, (2,)), {2}, (88, (5,)), (88, True, (5,), "new")),
    ],
)
def test_what_a_later_review_may_say(
    before: tuple[int, tuple[int, ...]],
    changed: set[int],
    now: tuple[int, tuple[int, ...]],
    expected: tuple[int, bool, tuple[int, ...], str],
) -> None:
    kept = after_earlier_review(_review(*now), _earlier(*before, changed))
    clarity, proof = kept.criteria
    assert (
        clarity.score,
        clarity.passed,
        clarity.slides,
        clarity.feedback,
    ) == expected
    assert proof.score == 90
    assert kept.passed is expected[1]


def test_the_overall_score_follows_what_was_kept() -> None:
    kept = after_earlier_review(_review(10, (5,)), _earlier(85, (), {3}))
    assert (kept.overall_score, kept.passed) == (89, True)
    still = after_earlier_review(_review(10, (5,), others=20), _earlier(85, (), {3}))
    assert (still.overall_score, still.passed) == (36, False)


def test_the_first_review_and_unknown_rules_are_left_alone() -> None:
    given = _review(50, (5,))
    assert after_earlier_review(given, None) is given
    other = EarlierReview((EarlierCriterion("tone", 90, True),), frozenset())
    assert after_earlier_review(given, other) is given
