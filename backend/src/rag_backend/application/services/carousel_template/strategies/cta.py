"""CTA centered strategy for the persistent Alter-Ego brand footer."""

import html
from collections.abc import Mapping

from typing_extensions import override

from rag_backend.application.services.carousel_template.helpers import _render_inline
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    closing_line,
    handle_with_at,
    slide_identity,
)
from rag_backend.application.services.carousel_template.slide_number import (
    format_slide_counter,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols.carousel import _RenderOptions

_SLIDE_TYPE_CTA = "cta"
_LINK_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3'
    'a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11'
    'a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>'
)


class CtaCenteredStrategy:
    """Renders the final CTA slide with creator avatar, name, handle, and follow CTA."""

    strategy_name = "cta_centered"
    display_name = "CTA Centered"
    supported_slide_types = frozenset({_SLIDE_TYPE_CTA})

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
        total_slides: int = opts.get("total_slides", 0)  # type: ignore[assignment]
        language: str = opts.get("language", "pt")  # type: ignore[assignment]
        identity = slide_identity(project)
        handle_html = html.escape(handle_with_at(identity.handle), quote=True)
        cta_text = _render_inline(closing_line(slide, project, language))
        counter = format_slide_counter(str(slide.get("number", "")), total_slides)
        return f"""\
  <div class="slide-content slide-closing">
    <div class="closing-card">
      <div class="slide-number">{counter}</div>{_avatar_html(identity)}
      <div class="closing-name">{html.escape(identity.name, quote=True)}</div>
      <div class="closing-handle">{handle_html}</div>{_website_html(identity)}
      <p class="closing-cta">{cta_text}</p>
    </div>
  </div>"""


def _avatar_html(identity: SlideIdentity) -> str:
    """The avatar block with its leading line break, or nothing."""
    if identity.avatar_src is None:
        return ""
    src = html.escape(identity.avatar_src, quote=True)
    name = html.escape(identity.name, quote=True)
    return f"""
      <div class="closing-avatar">
        <img src="{src}" alt="{name}" />
      </div>"""


def _website_html(identity: SlideIdentity) -> str:
    """The website line with its leading line break, or nothing."""
    if identity.website is None:
        return ""
    site = html.escape(identity.website, quote=True)
    return f"""
      <div class="closing-website">{_LINK_ICON}{site}</div>"""


__all__ = ["CtaCenteredStrategy"]
