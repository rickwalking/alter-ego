"""The object a slide shows, as the model chose it.

Gherkin: tests/features/etiqueta_template.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.slide_objects import (
    LABEL_MAX_CHARS,
    SLIDE_OBJECTS,
    clean_visual,
    object_choices,
    with_visual,
)


def _labels(*texts: str) -> list[dict[str, str]]:
    return [{"pt": text, "en": text} for text in texts]


def test_a_usable_choice_is_kept_and_trimmed() -> None:
    raw = {"object": " folder ", "labels": [{"pt": " a  b ", "en": "c"}], "extra": 1}
    assert clean_visual(raw) == {
        "object": "folder",
        "labels": [{"pt": "a b", "en": "c"}],
    }


@pytest.mark.parametrize("raw", [None, "folder", {}, {"object": " "}, {"object": 3}])
def test_a_choice_without_an_object_is_no_choice(raw: object) -> None:
    assert clean_visual(raw) is None
    assert with_visual({"a": 1}, {"visual": raw}) == {"a": 1}


# Scenario: Unknown object
def test_an_unknown_key_is_kept_for_the_template_to_report() -> None:
    assert clean_visual({"object": "u" * 90}) == {"object": "u" * 40, "labels": []}


# Scenario: Label text over the limit
@pytest.mark.parametrize("item", SLIDE_OBJECTS, ids=lambda item: item.key)
def test_each_object_has_its_own_label_limit(item: object) -> None:
    fits, over = "x" * item.max_chars, "x" * (item.max_chars + 1)
    assert item.max_chars <= LABEL_MAX_CHARS
    kept = clean_visual({"object": item.key, "labels": _labels(fits)})
    assert kept["labels"] == _labels(fits)
    assert clean_visual({"object": item.key, "labels": _labels(over)})["labels"] == []


# Scenario: Label text over the limit
@pytest.mark.parametrize("bad", ["", {"pt": "só um"}, {"pt": "", "en": "x"}, None])
def test_a_label_never_takes_the_place_of_a_bad_one(bad: object) -> None:
    raw = {"object": "mugs", "labels": [*_labels("Bia"), bad, *_labels("Téo")]}
    assert clean_visual(raw)["labels"] == _labels("Bia")


def test_labels_past_the_third_are_dropped() -> None:
    raw = {"object": "mugs", "labels": _labels("a", "b", "c", "d")}
    assert clean_visual(raw)["labels"] == _labels("a", "b", "c")
    assert clean_visual({"object": "mugs", "labels": "Bia"})["labels"] == []


def test_the_choice_travels_with_its_slide() -> None:
    choice = {"object": "keys", "labels": _labels("Bia")}
    assert with_visual({"a": 1}, {"visual": choice}) == {"a": 1, "visual": choice}


def test_the_prompt_lists_every_object_with_its_limit() -> None:
    lines = object_choices()
    assert len(lines) == len(SLIDE_OBJECTS) == 12
    assert lines[1].startswith("mugs: três canecas")
    assert lines[1].endswith("terceira pessoa (até 8 caracteres)")


# Scenario: A character the handwriting cannot draw
@pytest.mark.parametrize("text", ["Bia 💛", "a — b", "Бия", "Bia\u00ad", "Bia\u200b"])
def test_a_label_the_hand_cannot_draw_stays_blank(text: str) -> None:
    raw = {"object": "folder", "labels": _labels("Téo", text)}
    assert clean_visual(raw)["labels"] == _labels("Téo")


def test_curly_quotes_become_straight() -> None:
    raw = {"object": "folder", "labels": _labels("Bia\u2019s \u201cx\u201d")}
    assert clean_visual(raw)["labels"] == _labels('Bia\'s "x"')
