"""Words that a slide does not draw are not judged and hold nothing.

Gherkin: tests/features/undrawn_texts_ae0787.feature
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel.claims_approval import (
    held_scores,
    not_judged,
    page_scores,
    slides_under_minimum,
    without_words,
)
from rag_backend.application.services.carousel.persona_judge import VoiceJudge
from rag_backend.application.services.carousel.persona_slide_scoring import (
    SlideVoiceScoring,
    has_no_voice,
    score_slide_voices,
    voice_text,
)
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    _rescore,
    _State,
)
from rag_backend.application.services.carousel.slide_fix_targets import (
    TargetQuery,
    select_targets,
)
from rag_backend.application.services.carousel.slide_fix_types import SlideTarget
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.persona_score import lowest_overall

pytestmark = pytest.mark.unit

LOW, GOOD = 40.0, 82.0
POLICY = "hero_lower_third_v5"


def _slide(index: int, kind: str, **extra: object) -> dict[str, object]:
    texts = {"slide_type": kind, "heading": f"Title {index}", "body": f"Text {index}"}
    return {
        "slide_index": index,
        "slide_type": kind,
        "presentation_pt": {**texts, **extra},
        "presentation_en": dict(texts),
    }


def _state(first: float = GOOD, **extra: object) -> dict[str, object]:
    """A deck of two slides whose last one was scored on words nobody sees."""
    return {
        "localized_slides": [_slide(1, "content"), _slide(2, "cta", **extra)],
        "persona_scores": {"slide_1": {"overall": first}, "slide_2": {"overall": LOW}},
    }


async def test_the_unseen_words_of_the_last_slide_are_not_judged() -> None:
    """Scenario: The unseen words of the last slide are not judged"""
    judge = SimpleNamespace(evaluate_match=AsyncMock(return_value={"overall": GOOD}))
    drafts: list[object] = [
        {"title": "A", "draft_text": "One", "slide_type": "content"},
        {"title": "B", "draft_text": "Two", "slide_type": "cta"},
    ]
    scores = await score_slide_voices(
        SlideVoiceScoring(
            slide_drafts=drafts,
            judge=cast(VoiceJudge, judge),
            fallback=None,
            previous={"slide_2": {"overall": LOW}},
            concurrency=1,
        )
    )

    assert list(scores) == ["slide_1"]
    judge.evaluate_match.assert_awaited_once()


def test_what_the_last_slide_draws_is_judged() -> None:
    """Scenario: What the last slide draws is judged"""
    drawn = _slide(
        2, "cta", closing_line="Vem comigo.", added=[{"title": "", "body": "Até logo."}]
    )

    assert voice_text(drawn) == "Até logo.\nVem comigo."
    assert not has_no_voice(drawn)
    assert has_no_voice(_slide(2, "cta"))
    assert voice_text(_slide(1, "content")) == "Title 1\nText 1"
    assert not has_no_voice({"slide_type": "content"})


def test_a_carousel_held_by_unseen_words_goes_on() -> None:
    """Scenario: A carousel held by unseen words goes on"""
    state = _state()

    assert without_words(state) == not_judged(state) == {"slide_2"}
    assert lowest_overall(held_scores(state)) == GOOD
    assert slides_under_minimum(state) == {}
    assert list(page_scores(state)) == ["slide_1"]
    assert _voice_targets(state) == []


def test_other_slides_are_held_as_before() -> None:
    """Scenario: Other slides are held as before"""
    state = _state(first=LOW)

    assert slides_under_minimum(state) == {1: 40}
    assert _voice_targets(state) == [1]


def test_a_last_slide_that_says_something_is_held_for_it() -> None:
    """Scenario: What the last slide draws is judged"""
    state = _state(closing_line="Vem comigo.")

    assert not_judged(state) == frozenset()
    assert slides_under_minimum(state) == {2: 40}


def _voice_targets(state: dict[str, object]) -> list[int]:
    found = select_targets(
        TargetQuery(
            records=cast(list[dict[str, object]], state["localized_slides"]),
            state=state,
            policy_version=POLICY,
            phase=PHASE_CONTENT,
            voice_floor=70.0,
        )
    )
    return [
        target.slide_index
        for target in found.targets
        if any(issue.code == "voice_score_low" for issue in target.issues)
    ]


async def test_the_judge_is_not_asked_about_a_slide_without_words() -> None:
    """Scenario: Another fault of the last slide is still fixed"""
    scorer = SimpleNamespace(score=AsyncMock(return_value=10.0))
    context = cast(
        LoopContext,
        SimpleNamespace(
            tools=SimpleNamespace(scorer=scorer), deck=SimpleNamespace(scored=True)
        ),
    )
    target = SlideTarget(slide_index=2, record=_slide(2, "cta"), issues=(), score=LOW)
    changed = {**_slide(2, "cta"), "presentation_pt": {"heading": "Other"}}

    assert await _rescore(changed, _State(target), context) == (LOW, True)
    scorer.score.assert_not_awaited()
