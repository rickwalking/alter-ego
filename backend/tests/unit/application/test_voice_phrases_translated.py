"""A phrase of the voice left in Portuguese is corrected once and named.

Gherkin: tests/features/voice_phrases_translated_ae0798.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
    repair_blocked_content_gate,
)
from rag_backend.application.services.carousel.voice_phrase_check import (
    left_phrase_violations,
)
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    left_in_english,
    open_deck,
)
from tests.support.slide_editor import new_project, slide_rows
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
)

pytestmark = pytest.mark.unit

VOICE = ("minha querida", "gente")
_PT = "Minha querida, eu meço o tempo de cada revisão toda semana."
_LEFT = "Minha querida, I time every one of my reviews each week."
_GOOD = "My dear, I time every one of my reviews each week."
_PLACE = "3:en:body"


def _payload(body: str) -> dict[str, object]:
    title = "Revisar pede um dono" if body == _PT else "A review needs an owner"
    return {"slide_type": "content", "heading": title, "body": body}


def _deck() -> list[dict[str, object]]:
    return [
        {
            "slide_index": index,
            "slide_type": "content",
            "presentation_pt": _payload(_PT),
            "presentation_en": _payload(_LEFT if index == 3 else _GOOD),
        }
        for index in range(1, 8)
    ]


async def _corrected(
    repairer: FakeRepairer,
    phrases: tuple[str, ...] = VOICE,
    scope: frozenset[int] | None = None,
) -> dict[str, object]:
    state: dict[str, object] = {
        "presentation_policy_version": POLICY_V4,
        "localized_slides": _deck(),
    }
    context = GateRepairContext(repairer, compare=True, scope=scope, phrases=phrases)
    return await repair_blocked_content_gate(state, {}, context)


# Scenario: A form of address left in the English text
def test_the_phrase_is_named_with_its_place() -> None:
    (found,) = left_phrase_violations(VOICE, _deck())

    assert (found.code, found.slide_index, found.locale, found.field) == (
        "phrase_not_translated",
        3,
        "en",
        "body",
    )
    assert "minha querida" in found.message
    assert not found.is_blocker


# Scenario: The correction translates it
async def test_the_correction_translates_it() -> None:
    repairer = FakeRepairer({_PLACE: _GOOD})

    updates = await _corrected(repairer)

    assert repairer.calls == [[_PLACE]]
    (target,) = repairer.requests[0].targets
    assert any("minha querida" in problem for problem in target.problems)
    slides = cast(list[dict[str, dict[str, object]]], updates["localized_slides"])
    assert slides[2]["presentation_en"]["body"] == _GOOD
    assert slides[2]["presentation_pt"]["body"] == _PT


# Scenario: The correction leaves it
async def test_a_repeated_phrase_is_not_asked_for_again() -> None:
    repairer = FakeRepairer({_PLACE: _LEFT})

    assert await _corrected(repairer) == {}
    assert repairer.calls == [[_PLACE]]


# Scenario: Slides that were not rewritten
# Scenario: The phrases are those of the voice
@pytest.mark.parametrize(
    ("phrases", "scope"),
    [(VOICE, frozenset({5})), ((), None), (("na prática",), None)],
)
async def test_nothing_is_asked_for(
    phrases: tuple[str, ...], scope: frozenset[int] | None
) -> None:
    repairer = FakeRepairer({_PLACE: _GOOD})

    assert await _corrected(repairer, phrases, scope) == {}
    assert repairer.calls == []


# Scenario: Named in the editor
def test_the_editor_names_it_in_any_text() -> None:
    project = new_project(None)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    first = deck.current.slides[0]
    assert left_in_english(deck.current.slides, VOICE) == ()
    first.texts["en"]["heading"] = _LEFT

    (found,) = left_in_english(deck.current.slides, VOICE)

    assert (found.code, found.slide_index, found.locale, found.field) == (
        "phrase_not_translated",
        first.index,
        "en",
        "heading",
    )
    assert found.message == "Left in Portuguese: minha querida"
    assert not found.blocking
