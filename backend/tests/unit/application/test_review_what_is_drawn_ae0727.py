"""The words the reviewer gets are the words the template draws.

Gherkin: tests/features/review_what_is_drawn_ae0727.feature
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from dataclasses import replace
from typing import cast

import pytest

from rag_backend.application.services.carousel.types import SlideData, SlideDict
from rag_backend.application.services.carousel_template.etiqueta import drawn_words
from rag_backend.domain.models import CarouselProject
from tests.support.etiqueta_deck import (
    etiqueta_project,
    page_for,
    reference_slides,
)
from tests.support.insurance_deployment import serve_insurance

_TAG = re.compile(r"<[^>]+>")
_HIDDEN = "Isto não aparece"


@pytest.fixture(autouse=True)
def insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _plain(text: str) -> str:
    return "".join(html.unescape(_TAG.sub("", text)).replace("**", "").split())


def _section(page: str, number: int) -> str:
    section = page.split(f'data-etiqueta-slide="{number}"')[1].split("</section>")[0]
    return _plain(section)


def _words(
    project: CarouselProject, slides: Sequence[SlideData]
) -> dict[int, tuple[str, ...]]:
    given = [
        cast(
            SlideDict,
            {
                "number": each.slide_number,
                "type": each.slide_type,
                "heading": each.heading,
                "body": each.body,
                "tldr_strip": each.tldr_strip,
                "summary_points": each.summary_points,
                "stats": each.stats,
                "visual": each.visual,
            },
        )
        for each in slides
    ]
    drawn = drawn_words(project, given, "pt")
    return {number: slide.words for number, slide in drawn.items()}


# Scenario: The reviewer gets the words of every slide as they are drawn
def test_every_word_is_on_the_drawn_slide() -> None:
    project, slides = etiqueta_project(), reference_slides()
    page, words = page_for(project, slides, "pt"), _words(project, slides)
    assert list(words) == [each.slide_number for each in slides]
    for each in slides:
        section, read = _section(page, each.slide_number), words[each.slide_number]
        assert read
        assert all(_plain(text) in section for text in read)
    first, listed = slides[0], next(each for each in slides if each.summary_points)
    assert words[1][0] == first.heading
    assert words[1][-2:] == ("Bia", "Rodrigo")
    titles = [point["title"] for point in listed.summary_points or []]
    assert titles
    assert set(titles) <= set(words[listed.slide_number])


def _with_hidden(slide: SlideData) -> SlideData:
    """The slide with a text in every place its drawing leaves out."""
    points = slide.summary_points
    if points:
        filled = [*points, *([{"title": "a", "body": "b"}] * (4 - len(points)))]
        points = [*filled[:4], {"title": _HIDDEN, "body": _HIDDEN}]
    return replace(
        slide,
        tldr_strip=_HIDDEN if slide.body else slide.tldr_strip,
        summary_points=points,
        stats=[{"value": _HIDDEN, "label": _HIDDEN}],
    )


# Scenario: A saved text that is not drawn is left out
def test_a_text_that_is_not_drawn_is_left_out() -> None:
    project = etiqueta_project()
    slides = [_with_hidden(each) for each in reference_slides()]
    assert _plain(_HIDDEN) not in _plain(page_for(project, slides, "pt"))
    assert _HIDDEN not in str(_words(project, slides))


# Scenario: The last slide is judged by the sentence it draws
def test_the_last_slide_has_its_own_sentence() -> None:
    project, slides = etiqueta_project(), reference_slides()
    *others, last = slides
    saved = replace(last, heading=_HIDDEN, body=_HIDDEN)
    page = page_for(project, [*others, saved], "pt")
    sentence, *labels = _words(project, [*others, saved])[last.slide_number]
    assert last.slide_type == "cta"
    assert _HIDDEN not in (sentence, *labels)
    assert _plain(sentence) in _section(page, last.slide_number)
