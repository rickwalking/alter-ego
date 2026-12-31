"""The street in the exporter's browser: its slides are pieces of one picture.

Gherkin: tests/features/a_rua_abre_ae0823.feature
"""

from __future__ import annotations

import io
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest
from PIL import Image

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.constants.visual_templates import TEMPLATE_A_RUA_ABRE
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols import ExportConfig
from tests.support.company_families import (
    company_profile,
    company_project,
    with_notice,
)
from tests.support.family_deck import family_project
from tests.support.family_pages import family_page
from tests.support.served_companies import serve_companies

pytestmark = pytest.mark.integration

_FAMILY = TEMPLATE_A_RUA_ABRE
_APART = 60
"""Two neighbouring points differ by more than this where a shape ends between them."""

_SAME = 0.95
_ENDS = 1200
"""Where the pavement begins: a notice may lie on it, but not over the houses."""

_NOTICE = "Um aviso que a empresa precisa mostrar em cada publicação que ela faz. " * 3


def _slides(count: int) -> list[SlideData]:
    middle = [
        SlideData(number, "content", f"Pergunta {number}", "Um texto curto.")
        for number in range(2, count)
    ]
    return [
        SlideData(1, "intro", "Três perguntas difíceis", "E uma resposta."),
        *middle,
        SlideData(count, "cta", "", "", closing_line="Qual é a sua?"),
    ]


async def _shots(
    project: CarouselProject, count: int, folder: Path
) -> list[Image.Image]:
    own = replace(project, slide_count=count)
    page_html = run_design(own, _slides(count), template=CarouselTemplateBuilder())
    config = ExportConfig(template=_FAMILY, slide_count=count)
    async with family_page(page_html, folder, config) as page:
        slides = page.locator(".ig-slide-inner")
        shots = [await slides.nth(at).screenshot() for at in range(count)]
    return [Image.open(io.BytesIO(each)).convert("RGB") for each in shots]


def _same(one: Image.Image, two: Image.Image, tall: int) -> float:
    """How much of the right edge of ``one`` goes on at the left edge of ``two``."""
    right = one.crop((one.width - 1, 0, one.width, tall)).tobytes()
    left = two.crop((0, 0, 1, tall)).tobytes()
    points = [
        max(abs(right[at + by] - left[at + by]) for by in range(3)) <= _APART
        for at in range(0, len(right), 3)
    ]
    return sum(points) / len(points)


# Scenario: One street goes through all slides
@pytest.mark.parametrize("count", [5, 7, 10])
async def test_the_street_goes_on_over_every_edge(count: int, tmp_path: Path) -> None:
    shots = await _shots(family_project(_FAMILY), count, tmp_path)
    for one, two in pairwise(shots):
        assert _same(one, two, one.height) >= _SAME


# Scenario: A long notice does not break the street
async def test_a_long_notice_does_not_break_the_street(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_companies(monkeypatch)
    project = company_project(_FAMILY, with_notice(company_profile(), _NOTICE))
    shots = await _shots(project, 5, tmp_path)
    assert _same(shots[-2], shots[-1], _ENDS - 40) >= _SAME
