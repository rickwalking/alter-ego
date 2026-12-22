"""The personal decks' slide HTML, stylesheets and every single-slide layout."""

from __future__ import annotations

import re
from typing import cast
from uuid import UUID

from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.theme_resolver import resolve_theme
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.builder import (
    CarouselTemplateBuilder,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.domain.news_quote_cards import quote_card
from rag_backend.domain.protocols.carousel import SlideLayoutStrategy, _RenderOptions
from rag_backend.infrastructure.external import playwright_export
from rag_backend.infrastructure.external.playwright_export_pov import (
    pov_export_injection,
)
from tests.support.personal_baseline.inputs import (
    LANGUAGES,
    MODE_NEWS,
    MODE_POV,
    MODE_POV_NEWS,
    MODES,
    QUOTE,
    SLIDE_COPY,
    personal_project,
)

STYLE_PLACEHOLDER = "<style>[see styles.css]</style>"
_STYLE = re.compile(r"<style>(.*?)</style>", re.DOTALL)
_QUOTE_SLIDE = 7
_ITEMS = {
    "pt": [
        {"icon": "target", "icon_name": "target", "title": title, "body": body}
        for title, body in (
            ("Limite três agentes", "Mais que isso vira fila."),
            ("Leia o diff inteiro", "Resumo não é revisão."),
            ("Pare no primeiro erro", "O segundo custa mais."),
        )
    ],
    "en": [
        {"icon": "target", "icon_name": "target", "title": title, "body": body}
        for title, body in (
            ("Cap it at three agents", "More than that is a queue."),
            ("Read the whole diff", "A summary is not a review."),
            ("Stop at the first error", "The second one costs more."),
        )
    ],
}
_STATS = [
    {"value": "3x", "label": "PRs", "detail": "por semana"},
    {"value": "40", "label": "Revisões", "detail": "na fila"},
]


def slide_data(project: CarouselProject, number: int, language: str) -> SlideData:
    """One slide of the sample deck for ``project``'s mode."""
    policy = brief_for_project(project).policy
    slide_type = policy.slides[number - 1].slide_type
    heading, body = getattr(SLIDE_COPY[number - 1], language)
    slide = SlideData(number, slide_type, heading, body)
    if slide_type == "intro":
        slide.tldr_strip = "TL;DR"
    if slide_type == "summary":
        slide.summary_points = _ITEMS[language]
    if slide_type == "closing":
        slide.features = _ITEMS[language]
    if project.content_mode == MODE_POV_NEWS and number == _QUOTE_SLIDE:
        text = QUOTE.text_en if language == "en" else QUOTE.text_pt
        slide.insight = quote_card(QUOTE, text)
    return slide


def deck_html(mode: str, language: str) -> str:
    """The full page the exporter screenshots, through the real design step."""
    project = personal_project(mode)
    count = brief_for_project(project).policy.slide_count
    return run_design(
        project,
        [slide_data(project, number, language) for number in range(1, count + 1)],
        template=CarouselTemplateBuilder(),
        language=language,
        strategy_registry=bootstrap_strategies(),
    )


def deck_goldens(mode: str, language: str) -> dict[str, str]:
    """One deck's markup and its stylesheet, stored apart to keep diffs readable."""
    page = deck_html(mode, language)
    css = "\n".join(_STYLE.findall(page))
    markup = _STYLE.sub(STYLE_PLACEHOLDER, page)
    return {f"html/{mode}.{language}.html": markup, f"html/{mode}.css": css}


def _layout_project(strategy: SlideLayoutStrategy) -> CarouselProject:
    pov_layouts = {"hook_face", "statement", "save_checklist", "cta_follow"}
    mode = MODE_POV if strategy.strategy_name in pov_layouts else MODE_NEWS
    project = personal_project(mode)
    if strategy.strategy_name == "cover_card":
        project.slide_cover = SlideCover(
            kind="ai_image",
            asset_id=UUID("00000000-0000-4000-8000-000000000004"),
            staged_path="assets/covers/cover.webp",
        )
    return project


def layout_html(strategy: SlideLayoutStrategy, language: str) -> str:
    """One layout drawn with every structured field filled in."""
    project = _layout_project(strategy)
    heading, body = getattr(SLIDE_COPY[1], language)
    slide: dict[str, object] = {
        "number": "2",
        "type": min(strategy.supported_slide_types),
        "heading": heading,
        "body": body,
        "features": _ITEMS[language],
        "summary_points": _ITEMS[language],
        "stats": _STATS,
        "insight": {"quote": body, "attribution": "Fonte"},
        "tldr_strip": "TL;DR",
    }
    return strategy.render(
        slide,
        project,
        resolve_theme(project),
        options=cast(_RenderOptions, {"total_slides": 7, "language": language}),
    )


def layout_goldens() -> dict[str, str]:
    """Every registered layout in both languages, one file per language."""
    registry = bootstrap_strategies()
    strategies = [registry.get(row["name"]) for row in registry.list()]
    return {
        f"html/layouts.{language}.html": "\n".join(
            f"<!-- {strategy.strategy_name} -->\n{layout_html(strategy, language)}"
            for strategy in strategies
        )
        for language in LANGUAGES
    }


def export_goldens() -> dict[str, str]:
    """The type sizes the exporter injects before taking the screenshots."""
    return {
        "html/export_standard.js": playwright_export._CSS_INJECTION_BASE
        + pov_export_injection(hd=False),
        "html/export_hd.js": playwright_export._CSS_INJECTION_HD
        + pov_export_injection(hd=True),
    }


def all_html() -> dict[str, str]:
    """Every HTML and stylesheet golden, keyed by file name."""
    files = {**layout_goldens(), **export_goldens()}
    for mode in MODES:
        for language in LANGUAGES:
            files.update(deck_goldens(mode, language))
    return files


__all__ = ["all_html", "deck_goldens", "deck_html", "layout_html", "slide_data"]
