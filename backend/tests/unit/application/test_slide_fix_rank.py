"""Which copy of a slide the fixer keeps.

Gherkin: tests/features/beta_rehearsal_ae0659.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.slide_fix_rank import (
    better_copy,
    is_improvement,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.constants.slide_fix import ISSUE_VOICE_SCORE_LOW

pytestmark = pytest.mark.unit


def _copy(score: float | None, *rules: str) -> SlideTarget:
    codes = (*rules, ISSUE_VOICE_SCORE_LOW)
    issues = tuple(SlideIssue(code=code, message=code) for code in codes)
    return SlideTarget(slide_index=1, record={}, issues=issues, score=score)


@pytest.mark.parametrize(
    ("score", "keeps_score", "expected"),
    [(50.0, True, False), (60.0, True, True), (65.0, True, True), (50.0, False, True)],
)
def test_a_tie_goes_to_the_higher_score_of_a_company(
    score: float, keeps_score: bool, expected: bool
) -> None:
    """Scenario: A rewrite scores higher and is still under the floor"""
    candidate, best = _copy(score), _copy(60.0)
    kept = better_copy(candidate, best, keeps_score=keeps_score)
    assert (kept is candidate) is expected


@pytest.mark.parametrize(
    ("best", "stored", "keeps_score", "expected"),
    [
        (_copy(67.0), _copy(44.0), True, True),
        (_copy(67.0), _copy(44.0), False, False),
        (_copy(44.0), _copy(44.0), True, False),
        (_copy(None), _copy(44.0), True, False),
        (_copy(90.0, "emoji"), _copy(44.0), True, False),
        (_copy(40.0), _copy(44.0, "emoji"), False, True),
    ],
)
def test_what_is_worth_saving(
    best: SlideTarget, stored: SlideTarget, keeps_score: bool, expected: bool
) -> None:
    """Scenario: A rewrite scores higher and is still under the floor"""
    assert is_improvement(best, stored, keeps_score=keeps_score) is expected
