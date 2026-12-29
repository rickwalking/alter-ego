"""Gaps between the languages of a slide are named, and asked for once.

Feature: equal_languages_ae0781.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

import pytest

from rag_backend.application.services.carousel.content_gate_repair import (
    FieldRepairRequest,
)
from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
    repair_blocked_content_gate,
)
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    validate_localized_slides,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
)

pytestmark = pytest.mark.unit

_BODY = "Eu meço o tempo de cada revisão e corto 40% do que sobra na semana."
_BODY_EN = "I time every review and cut 40% of what is left over each week."
_OTHER_FIGURE = _BODY_EN.replace("40", "60")
_POINTS = (
    (
        "Leia o pedido",
        "Read the request",
        "Eu leio tudo antes.",
        "I read it all first.",
    ),
    ("Meça o tempo", "Time the work", "Eu anoto cada hora.", "I note every hour."),
    ("Corte o resto", "Cut the rest", "Eu tiro o que sobra.", "I drop what is left."),
)


def _payload(locale: int, body: str) -> dict[str, object]:
    return {
        "slide_type": "content",
        "heading": ("Revisar pede um dono", "A review needs an owner")[locale],
        "body": body,
        "features": [
            {"icon": "check", "title": each[locale], "body": each[2 + locale]}
            for each in _POINTS
        ],
    }


def _slide(
    body: str = _BODY, english: str = _BODY_EN, index: int = 3
) -> dict[str, object]:
    return {
        "slide_index": index,
        "slide_type": "content",
        "presentation_pt": _payload(0, body),
        "presentation_en": _payload(1, english),
    }


def _title(slide: dict[str, object], locale: str, title: str) -> None:
    payload = cast(dict[str, object], slide[f"presentation_{locale}"])
    cast(list[dict[str, object]], payload["features"])[0]["title"] = title


def _deck(slide: dict[str, object]) -> list[dict[str, object]]:
    """``slide`` among six good ones."""
    return [slide if index == 3 else _slide(index=index) for index in range(1, 8)]


def _found(slide: dict[str, object]) -> list[SlideValidationViolation]:
    return list(
        validate_localized_slides(_deck(slide), policy_version=POLICY_V4).violations
    )


def _named(slide: dict[str, object]) -> list[tuple[str, str | None, str | None, bool]]:
    return [(v.code, v.locale, v.field, v.is_blocker) for v in _found(slide)]


async def _repair(
    slide: dict[str, object],
    repairer: FakeRepairer,
    scope: frozenset[int] | None = None,
) -> dict[str, object]:
    report = validate_localized_slides(_deck(slide), policy_version=POLICY_V4)
    state: dict[str, object] = {
        "presentation_policy_version": POLICY_V4,
        "localized_slides": _deck(slide),
        "presentation_validation": {"blocking": report.blocking},
        "content_gate_validation": {"blocking": report.blocking},
    }
    context = GateRepairContext(repairer=repairer, compare=True, scope=scope)
    return await repair_blocked_content_gate(state, {}, context)


def _english_body(updates: Mapping[str, object]) -> object:
    slides = cast(list[dict[str, dict[str, object]]], updates["localized_slides"])
    return slides[2]["presentation_en"]["body"]


def test_equal_languages_name_nothing() -> None:
    assert _named(_slide()) == []


# Scenario: A slide body without its English text holds the slide
def test_a_missing_english_body_is_named() -> None:
    assert _named(_slide(english="")) == [("translation_missing", "en", "body", True)]


# Scenario: A Portuguese text that only the English has is named too
def test_a_missing_portuguese_body_is_named() -> None:
    (gap,) = _found(_slide(body=""))

    assert (gap.code, gap.locale, gap.is_blocker) == ("translation_missing", "pt", True)
    assert _BODY_EN[:20] in gap.message


# Scenario: A point title copied from Portuguese holds the slide
def test_a_copied_point_title_is_named() -> None:
    slide = _slide()
    _title(slide, "pt", "Revisão rápida")
    _title(slide, "en", "Revisão rápida")

    assert _named(slide) == [
        ("translation_not_english", "en", "features[0].title", True)
    ]


def test_a_term_both_languages_share_does_not_hold() -> None:
    slide = _slide()
    _title(slide, "pt", "Machine learning")
    _title(slide, "en", "Machine learning")

    assert _named(slide) == [
        ("translation_not_english", "en", "features[0].title", False)
    ]


# Scenario: A name is the same in both languages
def test_a_name_is_not_named() -> None:
    slide = _slide()
    _title(slide, "pt", "Claude Code")
    _title(slide, "en", "Claude Code")

    assert _named(slide) == []


# Scenario: Texts that give other figures are pointed out
def test_other_figures_are_pointed_out() -> None:
    (gap,) = _found(_slide(english=_OTHER_FIGURE))

    assert (gap.code, gap.field, gap.is_blocker) == (
        "translation_differs",
        "body",
        False,
    )
    assert "40" in gap.message
    assert "60" in gap.message


def _heading(slide: dict[str, object], locale: str, heading: str) -> None:
    cast(dict[str, object], slide[f"presentation_{locale}"])["heading"] = heading


_ENGLISH_TITLE = "I mistook a polished presentation for trust"


@pytest.mark.parametrize(
    ("locale", "wrong", "right"),
    [
        # Scenario: A Portuguese title written in English holds the slide
        ("pt", _ENGLISH_TITLE, "Confundi apresentação polida com confiança"),
        # Scenario: An English title written in Portuguese holds the slide
        ("en", "Quando eu parei de agradar", "When I stopped pleasing"),
    ],
)
async def test_a_title_in_the_other_language_is_repaired(
    locale: str, wrong: str, right: str
) -> None:
    slide = _slide()
    _heading(slide, locale, wrong)
    repairer = FakeRepairer({f"3:{locale}:heading": right})

    named = _named(slide)
    updates = await _repair(slide, repairer)

    assert named == [("wrong_language", locale, "heading", True)]
    assert repairer.calls[0] == [f"3:{locale}:heading"]
    slides = cast(list[dict[str, dict[str, object]]], updates["localized_slides"])
    assert slides[2][f"presentation_{locale}"]["heading"] == right


# Scenario: The same English sentence in both languages is wrong in Portuguese
def test_an_english_sentence_in_both_is_wrong_in_portuguese() -> None:
    slide = _slide()
    _heading(slide, "pt", _ENGLISH_TITLE)
    _heading(slide, "en", _ENGLISH_TITLE)

    assert ("wrong_language", "pt", "heading", True) in _named(slide)
    assert all(locale == "pt" for _, locale, _, _ in _named(slide))


# Scenario: A missing text is written once
async def test_a_missing_text_is_written() -> None:
    repairer = FakeRepairer({"3:en:body": _BODY_EN})

    updates = await _repair(_slide(english=""), repairer)

    assert repairer.calls == [["3:en:body"]]
    assert _english_body(updates) == _BODY_EN
    assert (
        cast(dict[str, object], updates["presentation_validation"])["blocking"] is False
    )


# Scenario: A text that differs is asked for once
async def test_a_differing_text_is_asked_for_once() -> None:
    repairer = FakeRepairer({"3:en:body": _OTHER_FIGURE})

    updates = await _repair(_slide(english=_OTHER_FIGURE), repairer)

    assert repairer.calls == [["3:en:body"]]
    assert updates == {}


async def test_a_differing_text_is_corrected() -> None:
    repairer = FakeRepairer({"3:en:body": _BODY_EN})

    updates = await _repair(_slide(english=_OTHER_FIGURE), repairer)

    assert _english_body(updates) == _BODY_EN


# Scenario: Slides outside a revision are not compared
async def test_a_slide_outside_the_revision_is_left_alone() -> None:
    repairer = FakeRepairer({"3:en:body": _BODY_EN})

    updates = await _repair(
        _slide(english=_OTHER_FIGURE), repairer, scope=frozenset({5})
    )

    assert (repairer.calls, updates) == ([], {})


class _TooLong(FakeRepairer):
    """Answers with the right figure in a text no slide has room for."""

    async def repair(self, request: FieldRepairRequest) -> dict[str, str]:
        await super().repair(request)
        return {each.target_id: " ".join([_BODY_EN] * 9) for each in request.targets}


# Scenario: A repair that would hold a good slide is dropped
async def test_a_repair_that_would_hold_the_slide_is_dropped() -> None:
    repairer = _TooLong({})

    assert await _repair(_slide(english=_OTHER_FIGURE), repairer) == {}
    assert repairer.calls[0] == ["3:en:body"]
