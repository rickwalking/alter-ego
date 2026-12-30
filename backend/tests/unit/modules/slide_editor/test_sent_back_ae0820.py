"""Which slides the editor opens for a carousel that has files.

Gherkin: tests/features/review_sends_back_ae0820.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.domain.models import CarouselStatus
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    EditorStage,
    open_deck,
)
from tests.support.slide_editor import new_project, review_state, slide_rows

Json = dict[str, object]
NEW_TITLE = "Um título que a revisão pediu"


def _deck(row_phase: str, state_phase: str | None, **fields: object) -> EditorDeck:
    """The deck of a carousel with rows, whose workflow has another title."""
    project = new_project(None, current_phase=row_phase, **fields)
    state: Json = {}
    if state_phase:
        state = review_state(None, state_phase)
        slides = cast(list[dict[str, Json]], state["localized_slides"])
        slides[0]["presentation_pt"]["heading"] = NEW_TITLE
    return open_deck(CarouselSource(project, slide_rows(project), state))


def _title(deck: EditorDeck) -> str:
    return deck.current.slides[0].texts["pt"]["heading"]


# Scenario: The new texts are approved and the carousel is reviewed again
# Scenario: New texts wait in the editor before their pictures
@pytest.mark.parametrize(
    ("phase", "stage"),
    [
        ("content", EditorStage.REVIEW),
        ("design", EditorStage.REVIEW),
        ("images", EditorStage.PICTURES),
    ],
)
def test_a_sent_back_carousel_opens_at_its_step(phase: str, stage: EditorStage) -> None:
    deck = _deck(phase, phase, status=CarouselStatus.COMPLETED)
    assert (deck.stage, _title(deck)) == (stage, NEW_TITLE)
    assert not any(slide.approved for slide in deck.current.slides)


# Scenario: A finished carousel is edited as before
@pytest.mark.parametrize("row_phase", ["final_review", "published"])
@pytest.mark.parametrize("state_phase", [None, "final_review", "content", "images"])
def test_a_carousel_at_its_last_step_is_finished(
    row_phase: str, state_phase: str | None
) -> None:
    deck = _deck(row_phase, state_phase, status=CarouselStatus.COMPLETED)
    assert deck.stage is EditorStage.FINISHED
    assert _title(deck) != NEW_TITLE
    assert all(slide.approved for slide in deck.current.slides)


# Scenario: A finished carousel is edited as before
@pytest.mark.parametrize("state_phase", [None, "final_review"])
def test_without_a_workflow_at_its_slides_it_is_finished(
    state_phase: str | None,
) -> None:
    deck = _deck("images", state_phase, status=CarouselStatus.COMPLETED)
    assert deck.stage is EditorStage.FINISHED


# Scenario: A finished carousel is edited as before
def test_missing_files_at_the_last_step_still_open_the_own_slides() -> None:
    deck = _deck(
        "final_review",
        "images",
        status=CarouselStatus.FAILED,
        phase_status="awaiting_human",
    )
    assert deck.stage is EditorStage.FINISHED
