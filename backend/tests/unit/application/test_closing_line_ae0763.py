"""The closing line of a carousel, as it is offered, kept and drawn.

Gherkin: tests/features/closing_line_ae0763.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.content_gate_repair_targets import (
    fill_missing_en_structure,
)
from rag_backend.application.services.carousel.editorial_translation_structure import (
    structured_translation,
)
from rag_backend.application.services.carousel.persona_slide_scoring import voice_text
from rag_backend.application.services.carousel.types import unpack_extras
from rag_backend.application.services.carousel_template.etiqueta import drawn_words
from rag_backend.application.services.carousel_template.identity import closing_line
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.modules.slide_editor.application.checks import slide_issues
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.application.work import (
    accept,
    fingerprint,
    work_from_records,
)
from rag_backend.modules.slide_editor.domain.models import SlideWork
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

LINE = "closing_line"
OWN = {"pt": "Conte sua história", "en": "Tell your story"}
STUDIOS = pytest.mark.parametrize("company", [None, TEST_COMPANY])


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None, *, strict: bool = False) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    state = {"claim_rules": {"blocks_slop": True}} if strict else {}
    return open_deck(CarouselSource(project, slide_rows(project), state))


def _with_line(deck: EditorDeck, lines: dict[str, str]) -> tuple[SlideWork, ...]:
    """The slides, with ``lines`` typed on the last one."""
    last = deck.current.slides[-1]
    texts = {language: {LINE: line} for language, line in lines.items()}
    return accept(deck.current.slides, [replace(last, texts=texts, approved=False)])


def _page(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


# Scenario: Offered with the studio's sentence
@STUDIOS
@pytest.mark.parametrize("language", ["pt", "en"])
def test_the_studios_sentence_is_a_text_of_the_last_slide(
    company: str | None, language: str
) -> None:
    deck = _deck(company)
    *others, last = deck.current.slides
    sentence = closing_line({}, deck.project, language)
    assert last.texts[language][LINE] == sentence
    assert not any(LINE in own for each in others for own in each.texts.values())
    painter = Painter(deck, bootstrap_strategies())
    drawn = painter.drawing(deck.current.slides, language, "/f/").page
    assert drawn.count(f'data-edit="{LINE}"') == 1


# Scenario: Offered with the studio's sentence
def test_work_kept_before_stays_open() -> None:
    deck = _deck()
    before = work_from_records(deck.records, approved=True)
    assert deck.current.based_on == fingerprint(before)
    assert deck.current.settled(before) == deck.current.slides


# Scenario: Offered with the studio's sentence
def test_a_deck_only_in_portuguese_gets_no_english_line() -> None:
    project = new_project(None)
    project.status = "completed"
    rows = slide_rows(project)
    for row in rows:
        row.extras = {k: v for k, v in row.extras.items() if k != "translation_en"}
    deck = open_deck(CarouselSource(project, rows, {}))
    assert LINE in deck.current.slides[-1].texts["pt"]
    assert LINE not in deck.current.slides[-1].texts.get("en", {})


# Scenario: Another line in the files
@STUDIOS
def test_another_line_is_drawn_in_its_language(company: str | None) -> None:
    deck = _deck(company)
    slides = _with_line(deck, {"pt": OWN["pt"]})
    assert OWN["pt"] in _page(deck, slides, "pt")
    english = _page(deck, slides, "en")
    assert OWN["pt"] not in english
    assert english == _page(deck, deck.current.slides, "en")


# Scenario: Another line in the files
@STUDIOS
def test_it_is_kept_with_the_slide(company: str | None) -> None:
    deck = _deck(company)
    record = deck.records_of(_with_line(deck, OWN))[-1]
    row = slide_rows(deck.project)[-1]
    row.extras = {**(row.extras or {}), "content_kind": "insight"}
    written = slide_with_copy(row, record)
    assert unpack_extras(written).closing_line == OWN["pt"]
    assert (written.extras or {})["translation_en"][LINE] == OWN["en"]
    assert (written.extras or {})["content_kind"] == "insight"
    again = work_from_records(localized_from_slides([written]), approved=True)[0]
    assert {name: own[LINE] for name, own in again.texts.items()} == OWN


# Scenario: Nobody changed it
@STUDIOS
@pytest.mark.parametrize("language", ["pt", "en"])
def test_an_unchanged_line_is_not_stored(company: str | None, language: str) -> None:
    deck = _deck(company)
    assert deck.records_of(deck.current.slides) == list(deck.records)
    assert LINE not in str(deck.records)
    page = _page(deck, deck.current.slides, language)
    assert closing_line({}, deck.project, language).split()[0] in page
    assert LINE not in page


# Scenario: Back to the studio's sentence
def test_the_studios_sentence_again_leaves_nothing() -> None:
    deck = _deck()
    own = deck.records_of(_with_line(deck, OWN))
    changed = replace(deck, records=tuple(own))
    assert changed.current.slides[-1].texts["pt"][LINE] == OWN["pt"]
    back = {name: closing_line({}, deck.project, name) for name in OWN}
    assert changed.records_of(_with_line(changed, back)) == list(deck.records)


# Scenario: Left empty
def test_an_empty_line_is_named() -> None:
    deck = _deck()
    slides = _with_line(deck, {"en": ""})
    found = {
        (i.code, i.locale, i.field, i.blocking) for i in slide_issues(deck, slides)
    }
    assert ("closing_line_empty", "en", LINE, True) in found
    assert LINE not in str(deck.records_of(slides))


# Scenario: Checked like the others
def test_a_stock_phrase_in_the_line_is_named() -> None:
    deck = _deck(strict=True)
    slides = _with_line(deck, {"pt": "Nos dias de hoje, siga"})
    found = {i.field for i in slide_issues(deck, slides) if i.code.startswith("slop")}
    assert LINE in found
    assert "Nos dias de hoje" in voice_text(deck.records_of(slides)[-1])


# Scenario: An emoji in the closing line
def test_an_emoji_in_the_line_is_named() -> None:
    deck = _deck(strict=True)
    slides = _with_line(deck, {"pt": "Siga a gente \U0001f600"})
    found = {
        (issue.code, issue.field, issue.blocking)
        for issue in slide_issues(deck, slides)
    }
    assert ("visible_emoji_forbidden", LINE, True) in found


# Scenario: Checked like the others
def test_the_final_score_reads_the_line_on_the_slide() -> None:
    project = new_project(TEST_COMPANY)
    slide = {"number": "1", "type": "cta", "heading": "h", "body": "b"}
    own = drawn_words(project, [{**slide, LINE: OWN["pt"]}], "pt")[1].words
    assert OWN["pt"] in own
    assert (
        closing_line({}, project, "pt") in drawn_words(project, [slide], "pt")[1].words
    )


# Scenario: Another line in the files
def test_no_repair_copies_the_line_into_english() -> None:
    pt = {"heading": "a", "body": "b", LINE: OWN["pt"]}
    record = {"presentation_pt": pt, "presentation_en": {"heading": "a", "body": "b"}}
    assert LINE not in fill_missing_en_structure(record)[0]["presentation_en"]
    assert structured_translation(pt, {}) == {}
