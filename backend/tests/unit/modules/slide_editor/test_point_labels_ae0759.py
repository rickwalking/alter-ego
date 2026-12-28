"""The handwritten label of a point stays with it.

Gherkin: tests/features/slide_points_ae0759.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.modules.slide_editor.domain.models import slides_from_json
from rag_backend.modules.slide_editor.domain.selection import Selection
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    EditorRefusalError,
    Painter,
    RewordRequest,
    SlideWork,
    Wish,
    accept,
    changed_slides,
    open_deck,
    placed_on,
    slide_issues,
    start_rewording,
    text_limits,
)
from tests.support.claim_rules import insurer_state
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit
POINTS = "summary_points"
LABELS = [("com nome", "named"), ("sem nome", "unnamed"), ("outro nome", "new name")]
HAND = re.compile(r'<text class="hand"[^>]*>([^<]*)</text>')


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(
    labels: list[tuple[str, str]] = LABELS, state: dict[str, object] | None = None
) -> EditorDeck:
    project = new_project(TEST_COMPANY)
    project.status = "completed"
    rows = slide_rows(project)
    _summary_row(rows).extras["visual"] = {
        "object": "tags",
        "labels": [{"pt": pt, "en": en} for pt, en in labels],
    }
    return open_deck(CarouselSource(project, rows, state or {}))


def _summary_row(rows: list[CarouselSlide]) -> CarouselSlide:
    return next(each for each in rows if (each.extras or {}).get(POINTS))


def _summary(slides: tuple[SlideWork, ...]) -> SlideWork:
    return next(each for each in slides if (each.lists or {}).get(POINTS))


def _arranged(slide: SlideWork, order: list[int]) -> SlideWork:
    """What a page sends: the points in ``order``, where -1 is a new one."""
    texts = {}
    for language, own in slide.texts.items():
        texts[language] = {p: t for p, t in own.items() if not p.startswith(POINTS)}
        for at, old in enumerate(order):
            for part, new in (("title", "Novo"), ("body", "Texto"), ("label", "")):
                text = own[f"{POINTS}[{old}].{part}"] if old >= 0 else new
                texts[language][f"{POINTS}[{at}].{part}"] = text
    icons = (slide.lists or {})[POINTS]
    chosen = tuple(icons[old] if old >= 0 else "eye" for old in order)
    return SlideWork(slide.index, texts, lists={POINTS: chosen})


def _saved(deck: EditorDeck, sent: SlideWork) -> tuple[SlideWork, ...]:
    own = [replace(each, approved=False) for each in deck.current.slides]
    return accept(own, [sent])


def _labels(slide: SlideWork, language: str) -> list[str]:
    count = len((slide.lists or {})[POINTS])
    own = slide.texts[language]
    return [own[f"{POINTS}[{at}].label"] for at in range(count)]


def _drawn(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> list[str]:
    """The handwriting on the slide with the points, in the page of the files."""
    page = Painter(deck, bootstrap_strategies()).final_page(slides, language)
    (section,) = re.findall(r'data-composition="tags".*?</section>', page, re.DOTALL)
    return HAND.findall(section)


def _record(deck: EditorDeck, slides: tuple[SlideWork, ...]) -> dict[str, object]:
    index = _summary(deck.current.slides).index
    return next(r for r in deck.records_of(slides) if r["slide_index"] == index)


def _codes(deck: EditorDeck, slides: tuple[SlideWork, ...]) -> list[tuple[object, ...]]:
    known = slide_issues(deck, deck.current.slides)
    found = [each for each in slide_issues(deck, slides) if each not in known]
    return [(each.code, each.locale, each.field) for each in found]


# Scenario: A label belongs to its point
@pytest.mark.parametrize("order", [[2, 0, 1], [1, 2], [2], [1, 0, 2]])
def test_a_label_moves_and_goes_with_its_point(order: list[int]) -> None:
    deck = _deck()
    slides = _saved(deck, _arranged(_summary(deck.current.slides), order))
    for at, language in enumerate(("pt", "en")):
        named = [LABELS[old][at] for old in order]
        assert _labels(_summary(slides), language) == named
        assert _drawn(deck, slides, language) == named


# Scenario: A label belongs to its point
def test_a_label_comes_back_with_an_earlier_version() -> None:
    deck = _deck()
    slide = _summary(deck.current.slides)
    changed = _saved(deck, _arranged(slide, [2, 0]))
    stored = slides_from_json([each.as_json() for each in deck.current.slides])
    back = placed_on(changed, stored)
    assert _summary(back).same_content(slide)
    assert _summary(placed_on(deck.current.slides, changed)).same_content(
        _summary(changed)
    )


def _before_labels(slides: tuple[SlideWork, ...]) -> tuple[SlideWork, ...]:
    raw = []
    for each in slides:
        kept = {key: value for key, value in each.as_json().items() if key != "lists"}
        kept["texts"] = {
            language: {p: t for p, t in own.items() if not p.endswith(".label")}
            for language, own in each.texts.items()
        }
        raw.append(kept)
    return slides_from_json(raw)


# Scenario: A label belongs to its point
def test_a_version_kept_before_labels_finds_them_by_the_points() -> None:
    deck = _deck()
    older = _before_labels(deck.current.slides)
    assert deck.current.settled(older) == deck.current.slides
    assert placed_on(deck.current.slides, older) == deck.current.slides
    changed = _saved(deck, _arranged(_summary(deck.current.slides), [2, 0, 1]))
    back = placed_on(changed, older)
    assert _labels(_summary(back), "pt") == [pt for pt, _ in LABELS]
    fewer = _saved(deck, _arranged(_summary(deck.current.slides), [2, 0, -1]))
    assert _labels(_summary(placed_on(fewer, older)), "en") == [
        "named",
        "",
        "new name",
    ]


# Scenario: A label belongs to its point
def test_every_point_can_go_and_come_back() -> None:
    deck = _deck()
    slide = _summary(deck.current.slides)
    none = _saved(deck, _arranged(slide, []))
    assert _record(deck, none)["visual"]["labels"] == []
    again = accept(none, [_arranged(slide, [0, 1, 2])])
    assert not changed_slides(deck.current.slides, again)


# Scenario: The label of a new point
def test_a_new_point_has_an_empty_label_and_no_number() -> None:
    deck = _deck()
    slide = _summary(deck.current.slides)
    slides = _saved(deck, _arranged(slide, [0, 1, 2, -1]))
    for at, language in enumerate(("pt", "en")):
        assert _drawn(deck, slides, language) == [label[at] for label in LABELS]
    assert not [code for code, *_ in _codes(deck, slides) if code == "point_empty"]
    path = f"{POINTS}[3].label"
    words = {"pt": {path: "e agora? \U0001f600"}, "en": {path: "what now?"}}
    slides = accept(slides, [SlideWork(slide.index, words)])
    assert _labels(_summary(slides), "pt")[3] == "e agora?"
    assert _drawn(deck, slides, "en")[3] == "what now?"
    assert text_limits(deck)[slide.index]["pt"][path].max_characters == 18


# Scenario: What a label can say
def test_a_label_that_cannot_stay_holds_the_slide() -> None:
    deck = _deck()
    index = _summary(deck.current.slides).index
    first, second = f"{POINTS}[0].label", f"{POINTS}[1].label"
    long = "um nome que não cabe aqui"
    slides = _saved(deck, SlideWork(index, {"pt": {first: long, second: ""}}))
    assert set(_codes(deck, slides)) == {
        ("label_too_long", "pt", first),
        ("point_empty", "pt", second),
    }


# Scenario: What a label can say
def test_a_label_is_read_by_the_claim_rules() -> None:
    deck = _deck(state=insurer_state())
    index = _summary(deck.current.slides).index
    path = f"{POINTS}[1].label"
    slides = _saved(deck, SlideWork(index, {"pt": {path: "garantido 100%"}}))
    assert [code for code, *_ in _codes(deck, slides) if code.startswith("claim_")]


# Scenario: What a label can say
def test_a_label_is_not_reworded() -> None:
    deck = _deck()
    slide = _summary(deck.current.slides)
    slides = _saved(deck, SlideWork(slide.index, {}))
    path = f"{POINTS}[0].label"
    request = RewordRequest(
        slide.index, "pt", path, Selection(0, 3, "com"), Wish.SHORTER
    )
    with pytest.raises(EditorRefusalError):
        start_rewording(deck, slides, request)


# Scenario: Labels nobody changed
@pytest.mark.parametrize("labels", [LABELS, LABELS[:2], []])
def test_labels_nobody_changed_stay_as_stored(labels: list[tuple[str, str]]) -> None:
    deck = _deck(labels)
    assert deck.records_of(deck.current.slides) == list(deck.records)
    own = [pt for pt, _ in labels] + ["1", "2", "3"][len(labels) :]
    assert _drawn(deck, deck.current.slides, "pt") == own
    slide = _summary(deck.current.slides)
    slides = _saved(deck, SlideWork(slide.index, {"pt": {"heading": "Outro título"}}))
    assert (
        _record(deck, slides)["visual"] == _record(deck, deck.current.slides)["visual"]
    )
    assert _drawn(deck, slides, "pt") == own


# Scenario: Labels nobody changed
def test_points_without_any_label_keep_their_numbers() -> None:
    deck = _deck([])
    slides = _saved(deck, _arranged(_summary(deck.current.slides), [2, 0, 1, -1]))
    assert _drawn(deck, slides, "pt") == ["1", "2", "3", "4"]


# Scenario: A label belongs to its point
def test_the_worker_gets_the_labels_of_an_approval() -> None:
    deck = _deck()
    slides = _saved(deck, _arranged(_summary(deck.current.slides), [2, 0, 1]))
    record = _record(deck, slides)
    state = {
        "localized_slides": list(deck.records),
        "slide_drafts": [dict(each) for each in deck.records],
    }
    updates = apply_localized_slide_edits(state, [record])
    for key in ("localized_slides", "slide_drafts"):
        (now,) = [e for e in updates[key] if e["slide_index"] == record["slide_index"]]
        assert now["visual"]["labels"][0] == {"pt": "outro nome", "en": "new name"}
