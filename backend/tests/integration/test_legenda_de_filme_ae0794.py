"""What only the film design promises: subtitles that can be read over any photo.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external import playwright_unreadable_text as reading
from rag_backend.infrastructure.external.playwright_export import _prepare_page
from tests.support.family_deck import KINDS, DeckCase, draw_family
from tests.support.family_pages import family_page, put_pictures

pytestmark = pytest.mark.integration

_FAMILY = "legenda_de_filme"
_SLIDE = ".ig-slide-inner"


# Scenario: A subtitle can be read over any photo
@pytest.mark.parametrize("color", ["#ffffff", "#ffe04a", "#000000"])
@pytest.mark.parametrize("longest", [False, True])
async def test_every_text_is_read_over_any_photo(
    color: str, tmp_path: Path, *, longest: bool
) -> None:
    put_pictures(tmp_path, color)
    config = ExportConfig(template=_FAMILY)
    html = draw_family(_FAMILY, DeckCase(longest=longest))
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        every = list(range(1, KINDS + 1))
        styled = reading.StyledPage(html, recolored=every, moved=[], config=config)
        assert await reading._judged(page, styled, _SLIDE) == frozenset()


# Scenario: A subtitle can be read over any photo
def test_no_photo_fades() -> None:
    assert "gradient" not in FAMILIES[_FAMILY].css


# Scenario: A photo is shown from more than one distance
def test_the_frames_of_a_list_show_pieces_of_one_photo() -> None:
    slides = draw_family(_FAMILY, DeckCase()).split('<div class="ig-post">')[1:]
    for slide, frames in ((slides[1], 4), (slides[3], 2), (slides[6], 4)):
        assert len(set(re.findall(r'<img src="([^"]+)"', slide))) == 1
        assert slide.count('class="slide-artwork"') == frames
        assert slide.count("cover-card-credit") <= 1
