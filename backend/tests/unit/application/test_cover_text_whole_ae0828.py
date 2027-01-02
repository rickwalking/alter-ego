"""The small text of a cover is whole in both languages, or it is not there.

Gherkin: tests/features/cover_text_whole_ae0828.feature
"""

from __future__ import annotations

from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.application.services.carousel.carousel_repair_pipeline import (
    compute_localized_repairs,
)
from rag_backend.application.services.carousel.claims_approval import (
    person_marks,
    slides_to_rework,
)
from rag_backend.application.services.carousel.copy_budget_limits import (
    LimitScope,
    slide_field_limits,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_review import (
    build_presentation_review_updates,
    has_blocking_presentation_validation,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.application.services.carousel.workflow_state_sanitize import (
    sanitize_slide_drafts,
)
from tests.unit.application.copy_budget_fit_fixtures_ae0588 import (
    EN_SENTENCES,
    FakeFitter,
    content_slide,
    locale_payload,
    localized_slide,
)

Slide = dict[str, object]

_NEW = ("educational_v2", "story_v1", "curiosities_v1", "hero_lower_third_v5")
_COVER_ROOM = {
    "pov_hook_v2": 52,
    "educational_v2": 90,
    "story_v1": 90,
    "curiosities_v1": 90,
    "hero_lower_third_v5": 180,
}
_FITS_PT = "O Copilot escreve uma função em 10 segundos."
_FITS_EN = "Copilot writes a function in 10 seconds."
_LONG_PT = (
    "O Copilot escreve uma função em 10 segundos e você leva uma manhã inteira "
    "para entender o que ele fez, por que fez e o que mais mudou no resto do código "
    "que ninguém pediu para ele mexer naquele dia"
)
_LONG_EN = (
    "Copilot writes a function in 10 seconds and you need a whole morning to "
    "understand what it did, why it did it and what else it changed in the rest of "
    "the code that nobody asked it to touch on that day"
)


def _cover(pt: str, en: str) -> Slide:
    return localized_slide(
        1,
        locale_payload("intro", "Quem revisa o código da máquina?", pt),
        locale_payload("intro", "Who reviews the code of a machine?", en),
    )


def _review(slide: Slide, policy: str) -> tuple[Slide, set[str]]:
    """The slide after the review of freshly written texts, and what blocks it."""
    updates = build_presentation_review_updates([slide], policy_version=policy)
    built = cast(list[Slide], updates["localized_slides"])[0]
    report = cast(dict[str, object], updates["presentation_validation"])
    found = cast(list[Slide], report["violations"])
    return built, {
        str(each["code"])
        for each in found
        if each["severity"] == "blocker" and each["slide_index"] is not None
    }


def _bodies(slide: Slide) -> tuple[object, object]:
    return tuple(
        cast(Slide, slide[key])["body"]
        for key in ("presentation_pt", "presentation_en")
    )


# Scenario: A cover text of which no sentence fits is left out
# Scenario: One language has no whole sentence that fits
# Scenario: A cover text that stops halfway is left out
@pytest.mark.parametrize("policy", [*_NEW, "pov_hook_v2"])
@pytest.mark.parametrize(
    ("pt", "en"),
    [
        (_LONG_PT, _LONG_EN),
        (_FITS_PT, _LONG_EN),
        (_LONG_PT, _FITS_EN),
        ("O Copilot escreve uma função em 10…", _FITS_EN),
        (_FITS_PT, "Copilot writes a function in 10..."),
    ],
)
def test_half_a_text_leaves_the_cover(policy: str, pt: str, en: str) -> None:
    built, blocks = _review(_cover(pt, en), policy)
    assert _bodies(built) == ("", "")
    assert blocks == set()


# Scenario: A text that is too long keeps its whole sentences
@pytest.mark.parametrize("policy", [*_NEW, "pov_hook_v2"])
def test_the_sentences_that_fit_stay(policy: str) -> None:
    slide = _cover(f"{_FITS_PT} {_LONG_PT}.", f"{_FITS_EN} {_LONG_EN}.")
    built, blocks = _review(slide, policy)
    assert _bodies(built) == (_FITS_PT, _FITS_EN)
    assert blocks == set()


def test_a_text_that_fits_is_not_touched() -> None:
    built, blocks = _review(_cover(_FITS_PT, _FITS_EN), "educational_v2")
    assert _bodies(built) == (_FITS_PT, _FITS_EN)
    assert blocks == set()


def test_a_missing_translation_is_still_reported() -> None:
    built, blocks = _review(_cover(_FITS_PT, ""), "educational_v2")
    assert _bodies(built) == (_FITS_PT, "")
    assert "translation_missing" in blocks


# Scenario: The text of another slide is never cut inside a sentence
@pytest.mark.parametrize("policy", [*_NEW, "pov_hook_v2"])
def test_another_slide_keeps_its_text_and_is_reported(policy: str) -> None:
    pt, en = f"{_LONG_PT} de trabalho com o time.", f"{_LONG_EN} at work with them all."
    built, blocks = _review(content_slide(3, pt_body=pt, en_body=en), policy)
    assert _bodies(built) == (pt, en)
    assert "body_too_long" in blocks


# Scenario: A contract that wants a text on the cover keeps it
@pytest.mark.parametrize("policy", ["educational_v1", "pov_hook_v1"])
def test_an_older_contract_keeps_the_cover_text(policy: str) -> None:
    built, blocks = _review(_cover(_LONG_PT, _LONG_EN), policy)
    assert _bodies(built) == (_LONG_PT, _LONG_EN)
    assert "body_too_long" in blocks


# Scenario: Drafts reach the step that shortens them whole
def test_cleaning_drafts_cuts_no_word() -> None:
    points = [{"icon_name": "eye", "title": _LONG_PT, "body": _LONG_PT}]
    pt = locale_payload("summary", _LONG_PT, _LONG_PT) | {"summary_points": points}
    draft = {"slide_index": 2, "title": "Título", "presentation_pt": pt}
    cleaned = sanitize_slide_drafts([draft])[0]
    assert cleaned["presentation_pt"] == pt
    assert cleaned["draft_text"] == _LONG_PT


# Scenario: The repair of a carousel cuts no text
@pytest.mark.parametrize("sentences", [_LONG_PT, f"{_FITS_PT} {_LONG_PT}."])
async def test_the_repair_keeps_a_long_text(sentences: str) -> None:
    slides = [_cover(sentences, _FITS_EN)]
    computed = await compute_localized_repairs(slides, policy_version="educational_v2")
    assert computed.repaired_slides == slides
    assert computed.blocking


# Scenario: A draft that leaked into a slide keeps whole sentences
async def test_a_leaked_draft_is_shortened_to_whole_sentences() -> None:
    leaked = f"**Body:** {_FITS_PT} {_LONG_PT}."
    computed = await compute_localized_repairs(
        [_cover(leaked, _FITS_EN)], policy_version="educational_v2"
    )
    assert _bodies(computed.repaired_slides[0]) == (_FITS_PT, _FITS_EN)


# Scenario: The text a person wrote is not shortened when the step runs again
def test_the_slides_a_person_wrote_are_not_reworked() -> None:
    deck = [_cover(_FITS_PT, _FITS_EN), content_slide(2, pt_body="Um.", en_body="One.")]
    state: Slide = {
        "localized_slides": deck,
        "presentation_validation": {"violations": []},
        "presentation_policy_version": "educational_v2",
        "persona_scores": {"slide_1": {"overall": 80}, "slide_2": {"overall": 80}},
    }
    assert slides_to_rework(state) is None
    updates = apply_localized_slide_edits(state, [_cover(_LONG_PT, _LONG_EN)])
    marked = state | updates | person_marks(state, {}, updates)
    assert slides_to_rework(marked) == frozenset({2})
    assert _bodies(cast(list[Slide], marked["localized_slides"])[0]) == (
        _LONG_PT,
        _LONG_EN,
    )


def test_approval_reads_an_over_long_cover_without_changing_it() -> None:
    slides = [_cover(_LONG_PT, _LONG_EN)]
    state = {
        "localized_slides": slides,
        "presentation_policy_version": "educational_v2",
    }
    has_blocking_presentation_validation(state)
    assert _bodies(slides[0]) == (_LONG_PT, _LONG_EN)


# Scenario: The cover has room for a sentence
@pytest.mark.parametrize(("version", "room"), _COVER_ROOM.items())
def test_the_room_of_a_cover_text(version: str, room: int) -> None:
    policy = load_presentation_policy(version)
    limits = slide_field_limits(LimitScope("intro"), policy)
    assert {each.field: each.max_characters for each in limits}["body"] == room


def _runner(fitter: FakeFitter) -> PhaseArtifactRunner:
    given = EditorialWorkflowStartInput(topic="t", audience="a", brief="b", sources=[])
    return PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=given,
            slide_draft_retry=AsyncMock(return_value=None),
            budget_fitter=fitter,
        )
    )


_LONG_BODY = f"{_LONG_PT} e que agora precisa de um dono que responda por ele"


def _written(number: int, text: str) -> Slide:
    """A slide as the writer leaves it: with the kind of its content."""
    slide = content_slide(number, pt_body=f"{text}.", en_body=EN_SENTENCES[number])
    for key in ("presentation_pt", "presentation_en"):
        cast(Slide, slide[key])["content_kind"] = "text"
    return slide


def _stored(slide: Slide) -> Slide:
    return {**slide, "title": "Título", "policy_version": "educational_v2"}


# Scenario: The text a person wrote is not shortened when the step runs again
@pytest.mark.parametrize("by_person", [True, False])
async def test_the_content_step_leaves_a_persons_text(by_person: bool) -> None:
    long = [
        _written(number, text)
        for number, text in (
            (1, _LONG_BODY),
            (2, _LONG_BODY.replace("Copilot", "Codex")),
        )
    ]
    state: Slide = {
        "project_id": "p",
        "outline": [{"slide_index": n, "title": "Título"} for n in (1, 2)],
        "slide_drafts": [_stored(slide) for slide in long],
        "localized_slides": long,
        "presentation_validation": {"violations": []},
        "presentation_policy_version": "educational_v2",
    }
    if by_person:
        before = {**state, "localized_slides": [_cover("x", "y"), long[1]]}
        state |= person_marks(before, {}, state)
    fitter = FakeFitter()
    updates = await _runner(fitter).ensure_for_phase(
        cast(CarouselWorkflowState, state | {"current_phase": "content"})
    )
    asked = {each for call in fitter.calls for each in call}
    assert asked == ({"2:pt:body"} if by_person else {"1:pt:body", "2:pt:body"})
    first = cast(list[Slide], updates["localized_slides"])[0]
    assert (_bodies(first)[0] == f"{_LONG_BODY}.") is by_person
