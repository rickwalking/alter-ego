"""Phase 4: design system.

Resolves the color theme, stamps design tokens onto the project, and
builds the PT HTML carousel string. Shared helper ``resolve_theme`` is
also used by the image-generation node so the vendor strategy gets the
same palette the template will render against.
"""

from __future__ import annotations

from pathlib import Path

from rag_backend.application.services.carousel.theme_resolver import (
    resolve_theme,
)
from rag_backend.application.services.carousel.types import (
    SlideData,
    SlideDict,
    subject_of,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
    family_of,
)
from rag_backend.application.services.carousel_template.identity import (
    closing_line,
    signature_in,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
)
from rag_backend.application.services.carousel_template.text_marks import (
    MarkUse,
    draw_marked,
)
from rag_backend.domain.citations import source_line
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.constants import (
    ENCODING_UTF8,
    LANGUAGE_EN,
    LANGUAGE_PT,
    SLIDE_TYPE_CTA,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import look_of

OVERRIDES_FILENAME = "design_overrides.css"


def _read_design_overrides(output_dir: str | None) -> str | None:
    """Read per-project CSS overrides from disk if present."""
    if not output_dir:
        return None
    path = Path(output_dir) / OVERRIDES_FILENAME
    if not path.exists():
        return None
    try:
        return path.read_text(encoding=ENCODING_UTF8)
    except OSError:
        return None


def _closing_line(
    slide: SlideData, project: CarouselProject, language: str
) -> str | None:
    """The last slide's line, so that it can be marked like its other texts."""
    if slide.slide_type != SLIDE_TYPE_CTA:
        return None
    return closing_line({CLOSING_LINE_KEY: slide.closing_line}, project, language)


def run_design(
    project: CarouselProject,
    slides: list[SlideData],
    *,
    template: CarouselTemplateBuilder,
    language: str | None = None,
    strategy_registry: SlideLayoutRegistry | None = None,
    strategy_name: str | None = None,
    editing: bool = False,
) -> str:
    """Resolve theme, stamp design tokens on the project, and build HTML.

    With ``editing``, every text named in a slide's ``text_sizes`` can be found in the
    page by its path. The ``etiqueta`` template and the design families size a text while
    they lay the slide out, so their marks carry no size of their own.
    """
    theme = resolve_theme(project)
    project.set_theme_colors(
        primary=theme["primary"],
        accent=theme["accent"],
        background=theme["background"],
    )

    project.design_tokens = CarouselTemplateBuilder.generate_design_tokens(project)

    looks = {s.slide_number: look_of(s.look) for s in slides}
    project.signature = signature_in(list(looks.values()))
    locale = LANGUAGE_EN if language == LANGUAGE_EN else LANGUAGE_PT
    measures_type = drawn_template(project) == TEMPLATE_ETIQUETA
    slide_dicts: list[SlideDict] = [
        {
            "number": str(s.slide_number),
            "type": s.slide_type,
            "heading": s.heading,
            "body": s.body,
            "features": s.features,
            "stats": s.stats,
            "insight": s.insight,
            "summary_points": s.summary_points,
            "tldr_strip": s.tldr_strip,
            "added": s.added,
            "closing_line": _closing_line(s, project, language or project.language),
            "citation": s.citation,
            "source_line": None if measures_type else source_line(s.citation, locale),
            "visual": s.visual,
            "text_sizes": (s.text_sizes or {}).get(locale),
            "look": looks[s.slide_number],
            "subject": subject_of(s),
        }
        for s in slides
    ]

    overrides = _read_design_overrides(project.output_dir)

    def draw(drawn: list[SlideDict]) -> str:
        return template.build_carousel_html(
            project,
            drawn,
            theme,
            design_overrides=overrides,
            language=language,
            strategy_registry=strategy_registry,
            strategy_name=strategy_name,
        )

    use = MarkUse(
        editing=editing,
        scaling=not measures_type and family_of(project) is None,
        weighing=not measures_type,
        language=locale,
    )
    return draw_marked(slide_dicts, draw, use)
