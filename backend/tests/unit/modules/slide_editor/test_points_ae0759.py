"""Points of a slide that are added, moved, taken out and given an icon.

Gherkin: tests/features/slide_points_ae0759.feature
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel_template.icon_registry import (
    render_lucide_icon,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.domain.slide_icons import EXTRA_ICONS, ICON_NAMES
from rag_backend.modules.slide_editor.application.drafts import SlideDrafts
from rag_backend.modules.slide_editor.domain.models import slides_from_json
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    EditorRefusalError,
    Painter,
    SlidesHeldError,
    SlideWork,
    accept,
    changed_slides,
    open_deck,
    placed_on,
    refuse_held,
    slide_issues,
    text_limits,
)
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit
POINTS = "summary_points"


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _rows(company: str | None = None) -> list[CarouselSlide]:
    return slide_rows(new_project(company))


def _deck(
    company: str | None = None, rows: list[CarouselSlide] | None = None
) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, rows or slide_rows(project), {}))


def _summary(deck: EditorDeck) -> SlideWork:
    return next(each for each in deck.current.slides if POINTS in (each.lists or {}))


def _points(slide: SlideWork, language: str) -> list[tuple[str, str]]:
    own = slide.texts[language]
    count = len((slide.lists or {})[POINTS])
    return [
        (own[f"{POINTS}[{at}].title"], own[f"{POINTS}[{at}].body"])
        for at in range(count)
    ]


def _arranged(slide: SlideWork, order: list[int], icons: list[str]) -> SlideWork:
    """What a page sends: the points in ``order``, where -1 is a new one."""
    texts = {}
    for language in slide.texts:
        known = _points(slide, language)
        texts[language] = {
            path: text
            for path, text in slide.texts[language].items()
            if not path.startswith(POINTS)
        }
        for at, old in enumerate(order):
            title, body = ("Ponto novo", "Texto novo") if old < 0 else known[old]
            texts[language][f"{POINTS}[{at}].title"] = title
            texts[language][f"{POINTS}[{at}].body"] = body
    return SlideWork(slide.index, texts, lists={POINTS: tuple(icons)})


def _saved(deck: EditorDeck, sent: SlideWork) -> tuple[SlideWork, ...]:
    own = [replace(each, approved=False) for each in deck.current.slides]
    return accept(own, [sent])


def _page(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


# Scenario: A new point with an icon
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_a_new_point_is_drawn(company: str | None) -> None:
    deck = _deck(company)
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    order = [*range(len(icons)), -1][-3:]
    sent = _arranged(slide, order, [*icons, "rocket"][-3:])
    slides = _saved(deck, sent)
    assert changed_slides(deck.current.slides, slides) == {slide.index}
    for language in ("pt", "en"):
        page = _page(deck, slides, language)
        assert "Ponto novo" in page
        assert (render_lucide_icon("rocket") in page) is (company is None)
        assert "Ponto novo" not in _page(deck, deck.current.slides, language)


# Scenario: Points change places
def test_a_point_that_moves_keeps_its_words_and_icon() -> None:
    rows = _rows()
    row = next(each for each in rows if (each.extras or {}).get(POINTS))
    extras = deepcopy(row.extras or {})
    extras[POINTS][0]["title"] = "Prazo (dias)"
    extras[POINTS][0]["icon_name"] = "eye"
    row.extras = extras
    deck = _deck(rows=rows)
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    assert icons[0] == "eye"
    order = [1, 2, 0]
    moved = _saved(deck, _arranged(slide, order, [icons[at] for at in order]))
    after = next(each for each in moved if each.index == slide.index)
    for language in ("pt", "en"):
        before = _points(slide, language)
        assert _points(after, language) == [before[at] for at in order]
    assert _points(after, "pt")[2][0] == "Prazo (dias)"
    assert (after.lists or {})[POINTS][2] == "eye"
    record = next(r for r in deck.records_of(moved) if r["slide_index"] == slide.index)
    stored = record["presentation_en"][POINTS]
    assert stored[2]["icon_name"] == "eye"
    assert [each["title"] for each in stored] == [t for t, _ in _points(after, "en")]


# Scenario: A point is taken out
def test_points_are_taken_out() -> None:
    deck = _deck()
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    gone = _points(slide, "pt")[0][0]
    fewer = _saved(deck, _arranged(slide, [1, 2], icons[1:3]))
    assert gone in _page(deck, deck.current.slides, "pt")
    assert gone not in _page(deck, fewer, "pt")
    none = _saved(deck, _arranged(slide, [], []))
    record = next(r for r in deck.records_of(none) if r["slide_index"] == slide.index)
    assert POINTS not in record["presentation_pt"]
    assert any(
        each.code == "summary_points_missing" for each in slide_issues(deck, none)
    )


# Scenario: Another icon
def test_only_the_chosen_icon_changes() -> None:
    deck = _deck()
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    slides = _saved(
        deck, SlideWork(slide.index, {}, lists={POINTS: ("rocket", *icons[1:])})
    )
    before = {r["slide_index"]: r for r in deck.records}
    for record in deck.records_of(slides):
        if record["slide_index"] != slide.index:
            assert record == before[record["slide_index"]]
            continue
        for key in ("presentation_pt", "presentation_en"):
            names = [each["icon_name"] for each in record[key][POINTS]]
            assert names == ["rocket", *icons[1:]]
            titles = [each["title"] for each in record[key][POINTS]]
            own = before[slide.index][key][POINTS]
            assert titles == [each["title"] for each in own]
    assert not [i for i in slide_issues(deck, slides) if "icon" in i.code]


# Scenario: Another icon
def test_every_icon_can_be_drawn_and_the_writers_know_only_theirs() -> None:
    assert all(render_lucide_icon(name).count("<svg") == 1 for name in ICON_NAMES)
    policy = load_presentation_policy(new_project(None).presentation_policy_version)
    assert not EXTRA_ICONS.keys() & set(policy.lucide_icon_allowlist)


# Scenario: A point without a text
@pytest.mark.parametrize("language", ["pt", "en"])
def test_a_point_missing_in_one_language_holds_the_slide(language: str) -> None:
    deck = _deck()
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    sent = _arranged(slide, [0, 1, -1], icons[:3])
    path = f"{POINTS}[2].body"
    texts = {each: dict(own) for each, own in sent.texts.items()}
    texts[language][path] = " "
    slides = _saved(deck, replace(sent, texts=texts))
    with pytest.raises(SlidesHeldError) as held:
        refuse_held(deck, slides, {slide.index})
    empty = [each for each in held.value.issues if each.code == "point_empty"]
    assert [(each.locale, each.field) for each in empty] == [(language, path)]


# Scenario: A point without a text
def test_an_empty_point_holds_the_slide_once_per_language() -> None:
    deck = _deck()
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    sent = _arranged(slide, [0, 1, 2, -1], [*icons[:3], ""])
    texts = {
        each: {p: "" if p.startswith(f"{POINTS}[3]") else t for p, t in own.items()}
        for each, own in sent.texts.items()
    }
    slides = _saved(deck, replace(sent, texts=texts))
    found = [each for each in slide_issues(deck, slides) if each.code == "point_empty"]
    assert [(each.locale, each.field, each.blocking) for each in found] == [
        ("pt", f"{POINTS}[3].title", True),
        ("en", f"{POINTS}[3].title", True),
    ]


# Scenario: A point without a text
def test_a_point_may_be_only_a_title() -> None:
    deck = _deck()
    slide = _summary(deck)
    path = f"{POINTS}[0].body"
    slides = _saved(deck, SlideWork(slide.index, {"pt": {path: ""}, "en": {path: ""}}))
    assert "point_empty" not in {each.code for each in slide_issues(deck, slides)}


def _without_points(row: CarouselSlide, *, only_english: bool) -> None:
    extras = deepcopy(row.extras or {})
    if only_english:
        extras["translation_en"][POINTS].pop()
    else:
        extras.pop(POINTS)
        extras["translation_en"].pop(POINTS)
    row.extras = extras


# Scenario: A list with missing points
def test_a_summary_without_points_gets_them() -> None:
    rows = _rows()
    row = next(each for each in rows if (each.extras or {}).get(POINTS))
    whole = _summary(_deck())
    _without_points(row, only_english=False)
    deck = _deck(rows=rows)
    slide = _summary(deck)
    assert (slide.lists or {})[POINTS] == ()
    limits = text_limits(deck)[slide.index]["pt"]
    assert limits[f"{POINTS}[3].title"].max_characters > 0
    icons = (whole.lists or {})[POINTS]
    slides = _saved(deck, _arranged(whole, list(range(len(icons))), list(icons)))
    after = next(each for each in slides if each.index == slide.index)
    assert _points(after, "en") == _points(whole, "en")
    assert _points(whole, "pt")[0][0] in _page(deck, slides, "pt")


# Scenario: A list with missing points
def test_a_point_missing_in_english_is_written_there() -> None:
    rows = _rows()
    row = next(each for each in rows if (each.extras or {}).get(POINTS))
    _without_points(row, only_english=True)
    deck = _deck(rows=rows)
    slide = _summary(deck)
    last = len((slide.lists or {})[POINTS]) - 1
    assert _points(slide, "en")[last] == ("", "")
    assert deck.records_of(deck.current.slides) == list(deck.records)
    words = {f"{POINTS}[{last}].title": "Last", f"{POINTS}[{last}].body": "Its text"}
    slides = _saved(deck, SlideWork(slide.index, {"en": words}))
    record = next(r for r in deck.records_of(slides) if r["slide_index"] == slide.index)
    assert record["presentation_en"][POINTS][last]["title"] == "Last"
    assert len(record["presentation_en"][POINTS]) == last + 1
    before = next(r for r in deck.records if r["slide_index"] == slide.index)
    assert record["presentation_pt"] == before["presentation_pt"]
    codes = {each.code for each in slide_issues(deck, slides)}
    assert "translation_shape_mismatch" not in codes


# Scenario: What cannot be a point
@pytest.mark.parametrize(
    "lists",
    [
        {"features": ("eye",)},
        {POINTS: ("skull",)},
        {POINTS: ("eye",) * 7},
    ],
)
def test_what_cannot_be_a_point_is_refused(lists: dict[str, tuple[str, ...]]) -> None:
    deck = _deck()
    with pytest.raises(EditorRefusalError):
        _saved(deck, SlideWork(_summary(deck).index, {}, lists=lists))


# Scenario: What cannot be a point
def test_a_text_after_the_last_point_is_refused() -> None:
    deck = _deck()
    slide = _summary(deck)
    texts = {"pt": {f"{POINTS}[5].title": "x"}}
    with pytest.raises(EditorRefusalError):
        _saved(deck, SlideWork(slide.index, texts))


# Scenario: Work kept before points could change
def test_older_work_has_the_points_of_the_carousel() -> None:
    deck = _deck()
    raw = [
        {key: value for key, value in each.as_json().items() if key != "lists"}
        for each in deck.current.slides
    ]
    older = slides_from_json(raw)
    assert all(each.lists is None for each in older)
    assert deck.current.settled(older) == deck.current.slides
    assert placed_on(deck.current.slides, older) == deck.current.slides
    assert changed_slides(deck.current.slides, deck.current.settled(older)) == set()
    drafts = SlideDrafts(Mock(), deck.current, lambda: datetime.now(UTC))
    assert drafts.current.based_on == deck.current.based_on


# Scenario: An earlier version with other points
def test_an_earlier_version_has_its_own_points() -> None:
    deck = _deck()
    slide = _summary(deck)
    icons = list((slide.lists or {})[POINTS])
    changed = _saved(deck, _arranged(slide, [2], [icons[2]]))
    stored = slides_from_json([each.as_json() for each in deck.current.slides])
    back = next(e for e in placed_on(changed, stored) if e.index == slide.index)
    assert back.same_content(slide)
    fewer = next(
        e for e in placed_on(deck.current.slides, changed) if e.index == slide.index
    )
    assert _points(fewer, "pt") == [_points(slide, "pt")[2]]


# Scenario: A point is taken out
def test_a_deleted_list_does_not_come_back_from_the_translation() -> None:
    deck = _deck()
    slide = _summary(deck)
    records = deck.records_of(_saved(deck, _arranged(slide, [], [])))
    edited = [each for each in records if each["slide_index"] == slide.index]
    translated = {"heading": "Old", "body": "Old", POINTS: [{"title": "Old"}]}
    state = {
        "localized_slides": list(deck.records),
        "translations_en": {str(slide.index): translated},
        "slide_drafts": [dict(each) for each in deck.records],
    }
    updates = apply_localized_slide_edits(state, edited)
    kept = updates["translations_en"]
    assert POINTS not in kept[str(slide.index)]
    (now,) = [
        each
        for each in updates["localized_slides"]
        if each["slide_index"] == slide.index
    ]
    assert POINTS not in now["presentation_en"]


# Scenario: More points than the slide draws
def test_a_point_the_slide_does_not_draw_holds_it() -> None:
    deck = _deck()
    slide = _summary(deck)
    sent = _arranged(slide, [0, 1, 2, -1, -1], ["eye"] * 5)
    slides = _saved(deck, sent)
    held = [each for each in slide_issues(deck, slides) if each.blocking]
    assert [each.code for each in held if each.field == POINTS] == ["too_many_points"]
    rows = _rows()
    row = next(each for each in rows if (each.extras or {}).get(POINTS))
    extras = deepcopy(row.extras or {})
    extras[POINTS] = (extras[POINTS] * 2)[:5]
    extras["translation_en"][POINTS] = (extras["translation_en"][POINTS] * 2)[:5]
    row.extras = extras
    older = _deck(rows=rows)
    codes = {each.code for each in slide_issues(older, older.current.slides)}
    assert "too_many_points" not in codes
