"""The design families in the exporter's browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest
from PIL import Image

from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.domain.protocols import ExportConfig
from rag_backend.domain.slide_fonts import FontsUnreachableError
from rag_backend.infrastructure.external import playwright_unreadable_text as reading
from rag_backend.infrastructure.external.playwright_clipped_text import clipped_slides
from rag_backend.infrastructure.external.playwright_export import (
    _capture_slides,
    _prepare_page,
)
from rag_backend.infrastructure.external.playwright_family import run_family_preflight
from rag_backend.infrastructure.external.playwright_geometry import (
    PlaywrightExportPreflightError,
)
from tests.support.family_deck import (
    CHOSEN_NAME,
    KINDS,
    DeckCase,
    draw_family,
    draw_slides,
    family_deck,
)
from tests.support.family_pages import family_page, put_pictures

pytestmark = pytest.mark.integration

_SLIDE = ".ig-slide-inner"
_CASES = [
    DeckCase(language, longest, points, pictures, list_body)
    for language, longest, points, pictures, list_body in product(
        ("pt", "en"), (False, True), (3, 4), (False, True), (False, True)
    )
]
_SOURCE = "Associação Brasileira das Indústrias de Biscoitos e Massas AB"
_REAL = [
    DeckCase(language, pictures=pictures, real=True, source=source)
    for language, pictures, source in product(
        ("pt", "en"), (False, True), ("", _SOURCE)
    )
]
_SOURCED = [
    DeckCase(language, longest=True, pictures=pictures, list_body=True, source=_SOURCE)
    for language, pictures in product(("pt", "en"), (False, True))
]


def _name(case: DeckCase) -> str:
    size = "longest" if case.longest else "short"
    shown = "pictures" if case.pictures else "bare"
    body = "-body" if case.list_body else ""
    body += ("-real" if case.real else "") + ("-source" if case.source else "")
    return f"{case.language}-{size}-{case.points}-{shown}{body}"


async def _unreadable(page: object, styled: reading.StyledPage) -> frozenset[int]:
    return await reading._judged(page, styled, _SLIDE)


# Scenario: The longest texts fit
# Scenario: A long text as the pipeline wrote it
# Scenario: The source of a slide has a place
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("case", [*_CASES, *_REAL, *_SOURCED], ids=_name)
async def test_every_text_fits_and_can_be_read(
    family: str, case: DeckCase, tmp_path: Path
) -> None:
    put_pictures(tmp_path)
    config = ExportConfig(template=family)
    html = draw_family(family, case)
    every = list(range(1, KINDS + 1))
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        assert await clipped_slides(page, _SLIDE) == frozenset()
        styled = reading.StyledPage(html, recolored=every, moved=[], config=config)
        assert await _unreadable(page, styled) == frozenset()


def _size(file: str) -> tuple[int, int]:
    with Image.open(file) as picture:
        return picture.size


# Scenario: The large files are the same drawing
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("hd", [False, True])
async def test_the_files_have_their_size(
    family: str, tmp_path: Path, *, hd: bool
) -> None:
    put_pictures(tmp_path)
    config = ExportConfig(template=family, hd=hd)
    html = draw_family(family, DeckCase(longest=True))
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        files = await _capture_slides(page, tmp_path, config)
    scale = 2 if hd else 1
    sizes = {_size(file) for file in files}
    assert len(files) == KINDS
    assert sizes == {(1080 * scale, 1350 * scale)}


# Scenario: A text that does not fit stops the files
@pytest.mark.parametrize("family", FAMILIES)
async def test_a_text_without_room_is_refused(family: str, tmp_path: Path) -> None:
    put_pictures(tmp_path)
    html = draw_family(family, DeckCase())
    grown = html.replace("Medir no olho", "Medir no olho " * 60)
    assert await _refused(grown, tmp_path) == {3}


# Scenario: A text that does not fit stops the files
@pytest.mark.parametrize("family", FAMILIES)
async def test_a_text_too_long_for_the_family_is_named(
    family: str, tmp_path: Path
) -> None:
    put_pictures(tmp_path)
    slides = family_deck(DeckCase(real=True))
    slides[1] = replace(slides[1], body=slides[1].body * 3)
    slides[5] = replace(slides[5], body=slides[5].body * 3)
    html = draw_slides(family, slides)
    assert await _refused(html, tmp_path) == {2, 6}


async def _refused(html: str, folder: Path) -> set[int | None]:
    """The slides the export names for a text without room."""
    async with family_page(html, folder, ExportConfig()) as page:
        with pytest.raises(PlaywrightExportPreflightError) as refused:
            await run_family_preflight(page)
    assert refused.value.report is not None
    found = refused.value.report.blocking_violations
    assert {item.code for item in found} == {"layout_copy_overflow"}
    return {item.slide_number for item in found}


# Scenario: A text that does not fit stops the files
@pytest.mark.parametrize(
    ("rule", "code"),
    [
        (".title{left:-300px!important}", "layout_copy_overflow"),
        (".title{top:-260px!important}", "layout_copy_overflow"),
        (".words{top:300px!important}", "layout_copy_overflow"),
        (None, "image_load_failed"),
    ],
)
async def test_each_check_fires(rule: str | None, code: str, tmp_path: Path) -> None:
    family = next(iter(FAMILIES))
    put_pictures(tmp_path)
    if rule is None:
        (tmp_path / "images" / "slide_4.jpg").unlink()
    sheet = f"<style>{rule or ''}</style></head>"
    html = draw_family(family, DeckCase()).replace("</head>", sheet)
    async with family_page(html, tmp_path, ExportConfig()) as page:
        with pytest.raises(PlaywrightExportPreflightError) as refused:
            await run_family_preflight(page)
    assert refused.value.report is not None
    assert code in {item.code for item in refused.value.report.blocking_violations}


# Scenario: The family's letters do not come
@pytest.mark.parametrize("family", FAMILIES)
async def test_missing_letters_stop_the_files(family: str, tmp_path: Path) -> None:
    put_pictures(tmp_path)
    config = ExportConfig(template=family)
    html = draw_family(family, DeckCase())
    async with family_page(html, tmp_path, config, reachable=False) as page:
        with pytest.raises(FontsUnreachableError):
            await _prepare_page(page, config)


_CREDIT_MEETS = """() => [...document.querySelectorAll('.look-credit')].map(each => {
  const a = each.getBoundingClientRect();
  const slide = each.closest('.ig-slide-inner');
  const area = slide.getBoundingClientRect();
  const inside = a.width && a.top >= area.top && a.bottom <= area.bottom
    && a.left >= area.left && a.right <= area.right;
  const met = [...slide.querySelectorAll(
    '[data-block], .look-credit, .look-label')].some(block => {
    if (block === each) return false;
    const b = block.getBoundingClientRect();
    return Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0
      && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0;
  });
  return Boolean(inside && !met);
})"""


# Scenario: The credit of a photo has a place
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("longest", [False, True])
async def test_a_credit_lies_over_no_text(
    family: str, tmp_path: Path, *, longest: bool
) -> None:
    put_pictures(tmp_path)
    credit = {
        "author": "Maria Fernanda de Albuquerque Cavalcanti",
        "licence": "CC BY 4.0",
        "page": "https://commons.wikimedia.org/wiki/File:Bolo.jpg",
    }
    look = {
        "label": {"pt": "Receita de domingo", "en": "Sunday", "color": "#23180f"},
        "backdrop": {"source": "picture", "picture": CHOSEN_NAME, "credit": credit},
    }
    case = replace(DeckCase(longest=longest), look=look)
    async with family_page(
        draw_family(family, case), tmp_path, ExportConfig(template=family)
    ) as page:
        await _prepare_page(page, ExportConfig(template=family))
        assert await page.evaluate(_CREDIT_MEETS) == [True] * KINDS
        labels = _CREDIT_MEETS.replace(".look-credit", ".look-label")
        assert await page.evaluate(labels) == [True] * KINDS
