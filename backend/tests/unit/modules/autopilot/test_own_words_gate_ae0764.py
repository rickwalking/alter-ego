"""The autopilot's rules for the voice score of a text a person wrote.

Feature: tests/features/own_words_autopilot_ae0764.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.modules.autopilot.constants import (
    GATE_CONTENT,
    PHASE_STATUS_AWAITING,
)
from rag_backend.modules.autopilot.domain.gate import (
    GateAction,
    GateSnapshot,
    SnapshotParts,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.autopilot.domain.snapshot import assemble_snapshot
from rag_backend.modules.autopilot.pov_constants import REASON_PERSONA_NOT_SCORED

pytestmark = pytest.mark.unit

_SLIDES = 2


def _snapshot(scores: dict[str, object], *own: str) -> GateSnapshot:
    return assemble_snapshot(
        SnapshotParts(
            state={
                "current_phase": GATE_CONTENT,
                "phase_status": PHASE_STATUS_AWAITING,
                "persona_scores": scores,
            },
            images=(),
            slides_total=_SLIDES,
            lock_version=1,
            stale=False,
            own_words=frozenset(own),
        )
    )


def test_a_persons_text_waits_for_no_score() -> None:
    """Scenario: A person's text waits for no new score"""
    late = {"overall": 60, "rescore_pending": True}
    scores: dict[str, object] = {"slide_1": late, "slide_2": late}

    assert _snapshot(scores).pending_rescores == (1, 2)
    assert _snapshot(scores, "slide_1").pending_rescores == (2,)


def test_an_opinion_carousel_written_by_a_person() -> None:
    """Scenario: A person wrote every slide of an opinion carousel"""
    snapshot = replace(_snapshot({}, "slide_1", "slide_2"), pov=True)

    assert decide(snapshot).action is GateAction.APPROVE


@pytest.mark.parametrize("own", [(), ("slide_1",)])
def test_an_opinion_carousel_with_a_slide_nobody_scored(own: tuple[str, ...]) -> None:
    """Scenario: An opinion carousel with one slide nobody scored"""
    decision = decide(replace(_snapshot({}, *own), pov=True))

    assert (decision.action, decision.reason) == (
        GateAction.ESCALATE,
        REASON_PERSONA_NOT_SCORED,
    )


def test_a_carousel_without_slides_is_nobodys_text() -> None:
    """Scenario: An opinion carousel with one slide nobody scored"""
    snapshot = _snapshot({})

    assert not snapshot.all_own_words
    assert not replace(snapshot, slides_total=0).all_own_words
