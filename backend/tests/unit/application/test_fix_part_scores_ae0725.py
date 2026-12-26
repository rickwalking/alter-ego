"""The automatic fix leaves no part scores of an earlier text.

Gherkin: tests/features/fix_part_scores_ae0725.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.application.services.carousel.persona_slide_scoring import (
    VOICE_TEXT_FINGERPRINT_KEY,
    text_fingerprint,
    voice_text,
)
from rag_backend.application.services.carousel.slide_fix_service import fix_patch
from rag_backend.application.services.carousel.slide_fix_types import SlideFixResult
from rag_backend.domain.constants.persona import PERSONA_SCORE_PART_KEYS
from tests.unit.application.copy_hygiene_fixtures_ae0401 import POV, prod_deck

PARTS: dict[str, object] = dict.fromkeys(PERSONA_SCORE_PART_KEYS, 40.0)
OLD_TEXT = "the text the parts are about"


def _entry(judged: str | None, result: SlideFixResult) -> dict[str, object]:
    """Slide 2's stored entry after the fix; ``judged`` is the text it was about."""
    before: dict[str, object] = {"overall": 50.0, **PARTS}
    if judged is not None:
        before[VOICE_TEXT_FINGERPRINT_KEY] = text_fingerprint(judged)
    state: dict[str, object] = {
        "localized_slides": prod_deck(),
        "presentation_policy_version": POV,
        "persona_scores": {"slide_2": before},
    }
    scores = cast(
        dict[str, dict[str, object]], fix_patch(state, [result])["persona_scores"]
    )
    return scores["slide_2"]


def _result(score: float, unscored_ticks: int = 0) -> SlideFixResult:
    return SlideFixResult(
        slide_index=2,
        fixed=True,
        record=prod_deck()[1],
        issues=(),
        attempts=(),
        score=score,
        unscored_ticks=unscored_ticks,
    )


@pytest.mark.unit
class TestPartScoresAfterAFix:
    @pytest.mark.parametrize("judged", [OLD_TEXT, None])
    def test_a_new_text_drops_the_old_parts(self, judged: str | None) -> None:
        # Scenario: A rewritten slide loses the part scores of its old text
        entry = _entry(judged, _result(85.0))
        assert entry["overall"] == 85.0
        assert not set(PERSONA_SCORE_PART_KEYS) & set(entry)

    def test_the_same_text_keeps_its_parts(self) -> None:
        # Scenario: A slide whose Portuguese text did not change keeps its part scores
        entry = _entry(voice_text(prod_deck()[1]), _result(50.0))
        assert entry["overall"] == 50.0
        assert PARTS.items() <= entry.items()

    def test_an_unscored_rewrite_keeps_the_old_score_whole(self) -> None:
        # Scenario: A rewrite nobody could score keeps the old score as a whole
        entry = _entry(OLD_TEXT, _result(50.0, unscored_ticks=1))
        assert (entry["overall"], entry["rescore_pending"]) == (50.0, True)
        assert PARTS.items() <= entry.items()
