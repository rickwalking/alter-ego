"""List slides in the exporter's browser: what fits is exported, the rest is refused.

Needs it once per machine: ``uv run playwright install chromium-headless-shell``.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import re
from pathlib import Path
from uuid import uuid4

import pytest
from PIL import Image

from rag_backend.application.services.carousel.copy_budget_limits import (
    LimitScope,
    slide_field_limits,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
    project_policy,
)
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.html_template import (
    build_carousel_html,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_export import (
    PlaywrightExportService,
)
from rag_backend.infrastructure.external.playwright_geometry import (
    PlaywrightExportPreflightError,
)

pytestmark = pytest.mark.integration

THEME = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
WORDS = "A receita pede uma medida certa de cenoura e fermento para o bolo crescer "
LISTS = {"summary": "summary_points", "closing": "features"}
POINTS = 4
PICTURE = re.compile(r'<img[^>]*src="(?!data:|https?:)([^"?]+)')


def _long(count: int) -> str:
    """Ordinary words, exactly ``count`` characters of them."""
    return (WORDS * (count // len(WORDS) + 1))[: count - 1].rstrip().ljust(count, ".")


def _project(mode: str, count: int) -> CarouselProject:
    return CarouselProject(
        topic="Bolo de cenoura",
        audience="Quem cozinha em casa",
        niche="Cozinha",
        slide_count=count,
        presentation_policy_version=create_time_policy_version(mode),
        content_mode=mode,
        hook_asset_id=uuid4(),
        hook_asset_staged_path="images/slide_1.jpg",
    )


def _deck(project: CarouselProject, body: str | None = None) -> list[SlideDict]:
    """Every list slide with its texts at their limit; ``body`` instead of its own."""
    policy = project_policy(project)
    deck = []
    for each in project_policy(project).slides:
        number, kind = str(each.slide_number), each.slide_type
        slide = SlideDict(number=number, type=kind, heading="Bolo fofo", body="Meça.")
        if kind in LISTS:
            room = {
                limit.field.rpartition("].")[2]: limit.max_characters
                for limit in slide_field_limits(LimitScope(kind, each.role), policy)
            }
            whole = slide_field_limits(LimitScope(kind, each.role), policy)
            own = {limit.field: limit.max_characters for limit in whole}
            point = {
                "icon_name": "target",
                "title": _long(room["title"]),
                "body": _long(90),
            }
            slide["heading"] = _long(own["heading"])
            slide["body"] = body or _long(own["body"])
            slide[LISTS[kind]] = [point] * POINTS
        deck.append(slide)
    return deck


async def _export(
    folder: Path, project: CarouselProject, body: str | None = None, *, hd: bool = False
) -> list[str]:
    page = build_carousel_html(
        project, _deck(project, body), THEME, strategy_registry=bootstrap_strategies()
    )
    for name in PICTURE.findall(page):
        (folder / name).parent.mkdir(exist_ok=True)
        Image.new("RGB", (512, 768), "white").save(folder / name)
    config = ExportConfig(
        hd=hd,
        policy_version=project.presentation_policy_version,
        slide_count=project.slide_count,
    )
    return await PlaywrightExportService.export_slides(page, str(folder), config)


# Scenario: A list slide with every text at its limit fits the page
@pytest.mark.parametrize("hd", [False, True], ids=["standard", "hd"])
@pytest.mark.parametrize(
    ("mode", "count"), [("news_analysis", 7), ("pov", 9), ("educational", 8)]
)
async def test_texts_at_their_limit_fit(
    tmp_path: Path, mode: str, count: int, *, hd: bool
) -> None:
    assert len(await _export(tmp_path, _project(mode, count), hd=hd)) == count


# Scenario: The export refuses a text that leaves the page at the top
async def test_a_text_that_leaves_the_page_is_refused(tmp_path: Path) -> None:
    project = _project("news_analysis", 7)
    with pytest.raises(PlaywrightExportPreflightError) as refused:
        await _export(tmp_path, project, _long(750))
    assert refused.value.report is not None
    found = refused.value.report.blocking_violations
    assert [(each.code, each.slide_number) for each in found] == [
        ("layout_copy_overflow", 2),
        ("layout_copy_overflow", 6),
    ]
    assert "slides 2, 6" in str(refused.value)
    assert not list(tmp_path.glob("slide_*.jpg"))
