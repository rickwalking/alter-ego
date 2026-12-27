"""Intro hero strategy — lower-third shell with badge, title, subtitle, TLDR."""

import html
from collections.abc import Mapping

from typing_extensions import override

from rag_backend.application.services.carousel_template.constants import swipe_text_for
from rag_backend.application.services.carousel_template.helpers import _render_inline
from rag_backend.application.services.carousel_template.lower_third_shell import (
    LowerThirdConfig,
    artwork_enabled,
    render_lower_third_shell,
)
from rag_backend.application.services.carousel_template.strategies.photo_errors import (
    ai_cover_src,
)
from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols.carousel import _RenderOptions

_SLIDE_TYPE_INTRO = "intro"
BADGE_MAX_CHARACTERS = 30


class IntroHeroStrategy:
    """Renders the first slide with badge, title, subtitle, and optional TLDR."""

    strategy_name = "intro_hero"
    display_name = "Intro Hero"
    supported_slide_types = frozenset({_SLIDE_TYPE_INTRO})

    @override
    def render(
        self,
        slide: Mapping[str, object],
        project: CarouselProject,
        _theme: Mapping[str, str],
        *,
        options: _RenderOptions | None = None,
    ) -> str:
        opts = options or {}
        heading = _render_inline(str(slide.get("heading") or ""))
        full_picture = opts.get("full_picture", False)
        audience = "" if full_picture else project.audience
        return render_lower_third_shell(
            LowerThirdConfig(
                slide_number=str(slide.get("number", "1")),
                total_slides=opts.get("total_slides", 0),
                copy_inner_html=_copy_html(
                    slide, _badge_html(project, full_picture=full_picture)
                ),
                artwork_alt=heading,
                overlay_classes="slide-overlay slide-1-bg-gradient",
                footer_html=_footer_html(
                    audience, str(opts.get("language", LANGUAGE_PT))
                ),
                include_counter=False,
                artwork_src=ai_cover_src(project),
                show_artwork=artwork_enabled(options),
            )
        )


def _copy_html(slide: Mapping[str, object], badge_html: str) -> str:
    heading = _render_inline(str(slide.get("heading") or ""))
    subtitle = _render_inline(str(slide.get("body") or ""))
    tldr = slide.get("tldr_strip")
    tldr_html = (
        f'<div class="s1-tldr">{_render_inline(str(tldr))}</div>' if tldr else ""
    )
    return (
        f"{badge_html}\n"
        f'      <h1 class="s1-title">{heading}</h1>\n'
        f'      <p class="s1-subtitle">{subtitle}</p>\n'
        f"      {tldr_html}"
    )


def _footer_html(audience: str, language: str) -> str:
    niche_html = (
        f'<span class="s1-niche">{html.escape(audience, quote=True)}</span>'
        if audience
        else ""
    )
    return (
        f'<div class="s1-footer">'
        f"{niche_html}"
        f'<span class="s1-swipe">{swipe_text_for(language)}</span>'
        f"</div>"
    )


def _badge_html(project: CarouselProject, *, full_picture: bool) -> str:
    """The subject above the title.

    A project keeps its whole topic as the subject when nobody named one. The
    full-picture look shows only a subject short enough to read, or none.
    """
    subject = " ".join(project.niche.split())
    whole_topic = subject.casefold() == " ".join(project.topic.split()).casefold()
    if full_picture and (
        not subject or whole_topic or len(subject) > BADGE_MAX_CHARACTERS
    ):
        return ""
    return (
        f'<div class="s1-badge">'
        f'<span class="s1-badge-dot"></span>'
        f"<span>{html.escape(project.niche, quote=True)}</span>"
        f"</div>"
    )


__all__ = ["BADGE_MAX_CHARACTERS", "IntroHeroStrategy"]
