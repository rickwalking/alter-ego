"""Approve the slides of a real carousel drawn by a design family, and make its files.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image
from playwright.async_api import Browser, Page

from rag_backend.api.routes.carousels.slide_editor_fit import unfit_texts, worked_on
from rag_backend.application.services.carousel.types import SlideData, pack_extras
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.carousel import CarouselProject, CarouselSlide
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external import playwright_export
from rag_backend.infrastructure.external.playwright_clipped_text import clipped_slides
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    Painter,
    SlideIssue,
    SlideWork,
    open_deck,
)
from tests.support.family_deck import (
    DeckCase,
    draw_family,
    family_deck,
    family_project,
)
from tests.support.family_pages import family_page, put_pictures, serve_fonts

pytestmark = pytest.mark.integration

every_family = pytest.mark.parametrize("family", FAMILIES)
_COUNT = 7
_LIST = 6
_TRANSLATED = ("heading", "body", "summary_points", "features", "closing_line")


@pytest.fixture(autouse=True)
def _fonts_from_here(monkeypatch: pytest.MonkeyPatch) -> None:
    opened = playwright_export.open_page

    async def with_fonts(browser: Browser, config: ExportConfig) -> Page:
        page = await opened(browser, config)
        await serve_fonts(page)
        return page

    monkeypatch.setattr(playwright_export, "open_page", with_fonts)


def _seven(language: str) -> list[SlideData]:
    """Cover, table, three texts, steps and closing, as a real carousel has them."""
    slides = family_deck(DeckCase(language, points=3, real=True))
    return [*slides[:_LIST], replace(slides[-1], slide_number=_COUNT)]


def _rows(project: CarouselProject) -> list[CarouselSlide]:
    rows = []
    for slide, english in zip(_seven("pt"), _seven("en"), strict=True):
        slide.translation_en = {
            name: value
            for name in _TRANSLATED
            if (value := getattr(english, name)) is not None
        }
        rows.append(
            CarouselSlide(
                project_id=project.id,
                slide_number=slide.slide_number,
                slide_type=slide.slide_type,
                heading=slide.heading,
                body=slide.body,
                extras=pack_extras(slide),
            )
        )
    return rows


def _editor(family: str, folder: Path) -> SimpleNamespace:
    """The carousel open in the editor, with its pictures in ``folder``."""
    put_pictures(folder)
    project = replace(
        family_project(family),
        slide_count=_COUNT,
        status="completed",
        output_dir=str(folder),
    )
    deck: EditorDeck = open_deck(CarouselSource(project, _rows(project), {}))
    return SimpleNamespace(deck=deck, painter=Painter(deck, bootstrap_strategies()))


async def _approved(
    editor: SimpleNamespace, slides: tuple[SlideWork, ...], index: int
) -> list[SlideIssue]:
    """What stops the approval of slide ``index``."""
    return await unfit_texts(editor, slides, {index} & worked_on(editor, slides))


# Scenario: Every slide of a real carousel is approved and its files are made
@every_family
async def test_every_slide_is_approved_and_drawn(family: str, tmp_path: Path) -> None:
    editor = _editor(family, tmp_path)
    slides = editor.deck.current.slides
    assert editor.deck.languages == ("pt", "en")
    for index in range(1, _COUNT + 1):
        assert await _approved(editor, slides, index) == []
    config = ExportConfig(template=family, slide_count=_COUNT)
    export = playwright_export.PlaywrightExportService.export_slides
    for language in editor.deck.languages:
        page = editor.painter.final_page(slides, language)
        files = await export(page, str(tmp_path), config)
        assert len(files) == _COUNT
        for file in files:
            with Image.open(file) as drawn:
                assert drawn.size == (1080, 1350)


def _three_times(slide: SlideWork, language: str, path: str) -> SlideWork:
    texts = dict(slide.texts[language])
    texts[path] = " ".join([texts[path]] * 3)
    return replace(slide, texts={**slide.texts, language: texts})


# Scenario: The refusal says which text is too long
@every_family
@pytest.mark.parametrize("language", ["pt", "en"])
async def test_a_text_too_long_is_named(
    family: str, language: str, tmp_path: Path
) -> None:
    editor = _editor(family, tmp_path)
    slides = tuple(
        _three_times(slide, language, "body") if slide.index == _LIST else slide
        for slide in editor.deck.current.slides
    )
    (issue,) = await _approved(editor, slides, _LIST)
    assert (issue.code, issue.slide_index, issue.locale, issue.field) == (
        "text_too_large_for_slide",
        _LIST,
        language,
        "body",
    )
    assert await _approved(editor, slides, _LIST - 1) == []


_LOWERED = "each => each.setAttribute('y', {})"


# Scenario: A drawn number that is really cut is still refused
@pytest.mark.parametrize(
    ("foot", "found"), [("560", set()), ("300", {3}), ("1400", {3})]
)
async def test_a_number_is_judged_by_its_letters(
    foot: str, found: set[int], tmp_path: Path
) -> None:
    family: str = "cartaz_de_feira"
    put_pictures(tmp_path)
    html = draw_family(family, DeckCase(real=True))
    async with family_page(html, tmp_path, ExportConfig(template=family)) as page:
        number = page.locator(".ig-slide-inner").nth(2).locator("svg text").first
        await number.evaluate(_LOWERED.format(foot))
        assert await clipped_slides(page, ".ig-slide-inner") == found
