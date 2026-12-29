"""What holds a slide in the editor, and what the export says of its size.

Gherkin: tests/features/slide_editor_ae0710.feature and
tests/features/law_warning_stays_ae0720.feature and
tests/features/equal_languages_ae0781.feature
"""

from __future__ import annotations

from dataclasses import replace
from unittest.mock import Mock

import pytest

from rag_backend.application.services.carousel_template.strategies.photo_errors import (
    HookPhotoError,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.constants.content_mode import ERR_HOOK_PHOTO_MISSING
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_export import overflowing_slides
from rag_backend.modules.slide_editor.application import drawing
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    EditorRefusalError,
    Painter,
    SlidesHeldError,
    SlideWork,
    accept,
    open_deck,
    overflowing,
    refuse_held,
    refuse_unfinished,
    slide_issues,
    text_limits,
)
from tests.support.claim_rules import (
    LAW_WARNING,
    LAW_WITHOUT_SOURCE,
    insurer_state,
)
from tests.support.personal_baseline.render import deck_html
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit
STUDIOS = (None, TEST_COMPANY)
_LONG = "Palavras demais para este lugar " * 6


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _finished(
    company: str | None, rows: list[CarouselSlide] | None = None
) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, rows or slide_rows(project), {}))


def _law_warnings(state: dict[str, object]) -> list[tuple[int | None, bool]]:
    """The slide of each law warning, and whether it holds the slide."""
    project = new_project(TEST_COMPANY)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), state))
    sent = SlideWork(7, {"pt": {"body": LAW_WITHOUT_SOURCE}})
    own = [replace(each, approved=False) for each in deck.current.slides]
    changed = accept(own, [sent])
    refuse_held(deck, changed, {7})
    return [
        (each.slide_index, each.blocking)
        for each in slide_issues(deck, changed)
        if each.code == LAW_WARNING
    ]


# Scenario: The editor warns about a law without a source
def test_a_law_without_a_source_is_a_warning() -> None:
    assert _law_warnings(insurer_state()) == [(2, False), (7, False)]


# Scenario: A studio without claim rules is not warned
def test_a_studio_without_claim_rules_is_not_warned() -> None:
    assert _law_warnings({}) == []


def _with_title(
    slides: tuple[SlideWork, ...], index: int, title: str = _LONG
) -> tuple[SlideWork, ...]:
    sent = SlideWork(index, {"pt": {"heading": title}})
    return accept([replace(each, approved=False) for each in slides], [sent])


def _portuguese_rows() -> list[CarouselSlide]:
    rows = slide_rows(new_project(TEST_COMPANY))
    for row in rows:
        row.extras = {
            key: value
            for key, value in (row.extras or {}).items()
            if key != "translation_en"
        }
    return rows


@pytest.mark.parametrize("company", STUDIOS)
def test_a_deck_without_a_problem_has_none(company: str | None) -> None:
    deck = _finished(company)
    assert slide_issues(deck, deck.current.slides) == ()
    assert text_limits(deck)[3]["pt"]["heading"].max_characters > 0


def test_a_text_missing_in_english_is_named() -> None:
    deck = _finished(TEST_COMPANY)
    sent = SlideWork(2, {"en": {"body": ""}})
    own = [replace(each, approved=False) for each in deck.current.slides]
    (issue,) = [
        each
        for each in slide_issues(deck, accept(own, [sent]))
        if each.code == "translation_missing"
    ]
    assert (issue.slide_index, issue.locale, issue.field) == (2, "en", "body")
    assert issue.blocking


# Scenario: A carousel only in Portuguese needs no English
def test_a_deck_only_in_portuguese_needs_no_english() -> None:
    deck = _finished(TEST_COMPANY, _portuguese_rows())
    assert deck.languages == ("pt",)
    assert all(slide.texts["en"] == {} for slide in deck.current.slides)
    assert slide_issues(deck, deck.current.slides) == ()
    changed = _with_title(deck.current.slides, 3)
    assert {each.locale for each in slide_issues(deck, changed)} == {"pt"}
    (edited,) = [r for r in deck.records_of(changed) if r["slide_index"] == 3]
    assert "presentation_en" not in edited


# Scenario: Text that does not fit
def test_a_finished_slide_is_held_only_for_what_changed() -> None:
    rows = slide_rows(new_project(TEST_COMPANY))
    rows[3].heading = _LONG
    deck = _finished(TEST_COMPANY, rows)
    own = deck.current.slides
    refuse_held(deck, own, {4})
    refuse_unfinished(deck, own)

    changed = _with_title(own, 3)
    refuse_held(deck, changed, {4, 5})
    with pytest.raises(SlidesHeldError) as held:
        refuse_held(deck, changed, {3})
    assert {(each.slide_index, each.field) for each in held.value.issues} >= {
        (3, "heading")
    }
    with pytest.raises(SlidesHeldError) as unfinished:
        refuse_unfinished(deck, changed)
    assert {each.slide_index for each in unfinished.value.issues} == {3}


def test_a_photo_that_is_gone_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    gone = Mock(side_effect=HookPhotoError(ERR_HOOK_PHOTO_MISSING, "carousel"))
    monkeypatch.setattr(drawing, "run_design", gone)
    deck = _finished(None)
    painter = Painter(deck, bootstrap_strategies())
    with pytest.raises(EditorRefusalError, match="slide_photo_missing"):
        painter.drawing(deck.current.slides, "pt", "/files/")


def _crowded(slide: SlideWork) -> SlideWork:
    """The slide with a long paragraph and every text at its largest."""
    long = " ".join(["Uma linha cheia de palavras para medir"] * 8)
    own = slide.texts["pt"]
    return replace(
        slide,
        texts={**slide.texts, "pt": {**own, "body": long}},
        sizes={"pt": dict.fromkeys(own, 3)},
    )


# Scenario: A resized text that does not fit
async def test_a_text_cut_off_by_its_card_is_found() -> None:
    deck = _finished(None)
    slides = [
        _crowded(slide) if slide.index == 3 else slide for slide in deck.current.slides
    ]
    page = Painter(deck, bootstrap_strategies()).final_page(slides, "pt")
    assert await overflowing(deck, page) == {3}


@pytest.mark.parametrize("company", STUDIOS)
async def test_texts_at_their_own_size_fit(company: str | None) -> None:
    deck = _finished(company)
    page = Painter(deck, bootstrap_strategies()).final_page(deck.current.slides, "pt")
    assert await overflowing(deck, page) == frozenset()


# Scenario: A word too long for the slide is not approved
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_word_wider_than_the_slide_is_found(company: str | None) -> None:
    deck = _finished(company)
    slides = _with_title(deck.current.slides, 3, "Beneficiário" + "s" * 60)
    page = Painter(deck, bootstrap_strategies()).final_page(slides, "pt")
    assert await overflowing(deck, page) == {3}


def _no_file(_name: str) -> None:
    """A page whose pictures do not exist yet."""


@pytest.mark.parametrize("mode", ["pov", "pov_news"])
async def test_a_tight_title_is_not_cut_off(mode: str) -> None:
    config = ExportConfig(template="neon")
    assert (
        await overflowing_slides(deck_html(mode, "pt"), config, _no_file) == frozenset()
    )


# Scenario: The size of a text
async def test_the_paper_template_grows_a_text_only_as_far_as_it_fits() -> None:
    deck = _finished(TEST_COMPANY)
    slides = [_crowded(slide) for slide in deck.current.slides]
    page = Painter(deck, bootstrap_strategies()).final_page(slides, "pt")
    assert await overflowing(deck, page) == frozenset()
