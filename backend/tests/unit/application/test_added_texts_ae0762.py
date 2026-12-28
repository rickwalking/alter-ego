"""The texts a person added to a slide, as they are kept and drawn.

Gherkin: tests/features/added_texts_ae0762.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.persona_slide_scoring import voice_text
from rag_backend.application.services.carousel.types import (
    slides_data_for_language,
    unpack_extras,
)
from rag_backend.application.services.carousel_template.etiqueta import drawn_words
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.slide_look import clean_look
from rag_backend.modules.slide_editor.application.checks import slide_issues
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.application.work import (
    accept,
    look_with_added,
    placed_on,
    records_with_work,
    work_from_records,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

THIRD = 2
NOTE = {"pt": "Minha opinião", "en": "My opinion"}
TIP = {"pt": "Salve este post", "en": "Save this post"}


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None, *, strict: bool = False) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    state = {"claim_rules": {"blocks_slop": True}} if strict else {}
    return open_deck(CarouselSource(project, slide_rows(project), state))


def _with_texts(slide: SlideWork) -> SlideWork:
    """The slide as a page sends it, with a note and a bullet."""
    texts = {
        language: {
            **own,
            "added[0].title": NOTE[language],
            "added[1].title": TIP[language],
        }
        for language, own in slide.texts.items()
    }
    lists = {**(slide.lists or {}), "added": ("", "target")}
    look = clean_look({"moves": {"added[1]": {"x": 30, "y": 400}}})
    return replace(slide, texts=texts, lists=lists, look=look, approved=False)


def _added(deck: EditorDeck) -> tuple[SlideWork, ...]:
    slides = deck.current.slides
    return accept(slides, [_with_texts(slides[THIRD])])


def _page(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


# Scenario: An added text in the files
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
@pytest.mark.parametrize("language", ["pt", "en"])
def test_added_texts_are_drawn_where_they_were_put(
    company: str | None, language: str
) -> None:
    deck = _deck(company)
    page = _page(deck, _added(deck), language)
    assert NOTE[language] in page
    assert TIP[language] in page
    assert page.count('<span class="added-icon"') == 1
    assert '.added-item[data-added="0"] { display: flex; left: calc(90 *' in page
    assert (
        '.added-item[data-added="1"] { display: flex; left: calc(120 * '
        "var(--px, 1px)); top: calc(490 * var(--px, 1px)); }"
    ) in page


# Scenario: An added text in the files
def test_a_larger_text_is_as_large_in_the_paper_template() -> None:
    deck = _deck(TEST_COMPANY)
    slides = list(_added(deck))
    slides[THIRD] = replace(slides[THIRD], sizes={"pt": {"added[1].title": 2}})
    page = _page(deck, tuple(slides), "pt")
    assert page.count('<div class="added-text" style="font-size:calc(') == 1


# Scenario: Nothing added
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_a_deck_without_added_texts_is_drawn_as_before(company: str | None) -> None:
    deck = _deck(company)
    page = _page(deck, deck.current.slides, "pt")
    assert "added" not in page
    assert "data-moves" not in page
    assert all("added" not in (slide.lists or {}) for slide in deck.current.slides)


# Scenario: Kept with the carousel
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_the_slide_keeps_them_and_all_it_had(company: str | None) -> None:
    deck = _deck(company)
    row = slide_rows(deck.project)[THIRD]
    row.extras = {**(row.extras or {}), "content_kind": "features"}
    record = localized_from_slides([row])[0]
    work = work_from_records([record], approved=False)[0]
    accepted = accept([work], [_with_texts(work)])
    written = slide_with_copy(row, records_with_work([record], accepted)[0])
    data = unpack_extras(written)
    assert [item["title"] for item in data.added or []] == [NOTE["pt"], TIP["pt"]]
    assert [item.get("icon_name") for item in data.added or []] == [None, "target"]
    english = slides_data_for_language([data], "en")[0]
    assert [item["title"] for item in english.added or []] == [NOTE["en"], TIP["en"]]
    kept = dict(written.extras or {})
    assert kept["content_kind"] == "features"
    assert kept.get("features") == (row.extras or {}).get("features")
    again = localized_from_slides([written])
    assert work_from_records(again, approved=False)[0].lists == accepted[0].lists


# Scenario: Taken away again
def test_a_deleted_text_leaves_nothing() -> None:
    deck = _deck()
    slides = _added(deck)
    first = deck.current.slides
    without = replace(first[THIRD], look={}, approved=False)
    cleared = accept(slides, [without])
    assert cleared[THIRD].lists == {
        name: icons for name, icons in (first[THIRD].lists or {}).items()
    }
    assert not any(
        path.startswith("added")
        for own in cleared[THIRD].texts.values()
        for path in own
    )
    row = slide_rows(deck.project)[THIRD]
    record = localized_from_slides([row])[0]
    kept = records_with_work([record], [slides[THIRD]])
    assert (
        records_with_work(kept, [cleared[THIRD]])[0]["presentation_pt"]
        == (record["presentation_pt"])
    )


# Scenario: Taken away again
def test_an_older_version_brings_them_or_takes_them_away() -> None:
    deck = _deck()
    plain, added = deck.current.slides, _added(deck)
    assert "added" not in (placed_on(added, plain)[THIRD].lists or {})
    back = placed_on(plain, added)[THIRD]
    assert (back.lists or {})["added"] == ("", "target")
    assert back.texts["pt"]["added[0].title"] == NOTE["pt"]


# Scenario: Taken away again
@pytest.mark.parametrize("icons", [("",) * 7, ("no-such-icon",)])
def test_too_many_or_an_unknown_icon_are_refused(icons: tuple[str, ...]) -> None:
    slides = _deck().current.slides
    lists = {**(slides[THIRD].lists or {}), "added": icons}
    with pytest.raises(EditorRefusalError):
        accept(slides, [replace(slides[THIRD], lists=lists, approved=False)])


# Scenario: Written in one language
def test_a_text_missing_in_english_is_named() -> None:
    deck = _deck()
    slides = list(_added(deck))
    english = {**slides[THIRD].texts["en"], "added[0].title": ""}
    texts = {**slides[THIRD].texts, "en": english}
    slides[THIRD] = replace(slides[THIRD], texts=texts)
    found = {(i.code, i.locale, i.field) for i in slide_issues(deck, slides)}
    assert ("point_empty", "en", "added[0].title") in found


# Scenario: Checked like the others
def test_a_stock_phrase_in_an_added_text_is_named() -> None:
    deck = _deck(strict=True)
    slides = list(_added(deck))
    typed = {**slides[THIRD].texts["pt"], "added[0].title": "Nos dias de hoje"}
    texts = {**slides[THIRD].texts, "pt": typed}
    slides[THIRD] = replace(slides[THIRD], texts=texts)
    found = {i.field for i in slide_issues(deck, slides) if i.code.startswith("slop")}
    assert "added[0].title" in found
    record = {"presentation_pt": {"added": [{"title": NOTE["pt"], "body": ""}]}}
    assert NOTE["pt"] in voice_text(record)


# Scenario: Checked like the others
def test_the_final_score_reads_them_on_every_slide() -> None:
    project = new_project(TEST_COMPANY)
    added = [{"title": NOTE["pt"]}]
    slides = [
        {"number": "1", "type": kind, "heading": "h", "body": "b", "added": added}
        for kind in ("content", "cta")
    ]
    for slide in slides:
        assert NOTE["pt"] in drawn_words(project, [slide], "pt")[1].words


# Scenario: In the way
def test_a_slide_with_an_added_text_is_looked_at() -> None:
    deck = _deck()
    plain = replace(_with_texts(deck.current.slides[THIRD]), look=None)
    look = look_with_added(plain)
    assert look is not None
    assert set(look.moves) == {"added[0]", "added[1]"}
    assert look_with_added(deck.current.slides[THIRD]) is None
