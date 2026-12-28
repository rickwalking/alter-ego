"""CTA-follow strategy: one specific action by goal (POV last slide).

The website mention is kept small: the goal is followers, not site visits.
"""

import html
from collections.abc import Mapping

from typing_extensions import override

from rag_backend.application.services.carousel_template.helpers import _render_inline
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    closing_line,
    slide_identity,
)
from rag_backend.application.services.carousel_template.pov_shell import handle_html
from rag_backend.application.services.carousel_template.slide_number import (
    format_slide_counter,
)
from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols.carousel import _RenderOptions

CTA_FOLLOW_STRATEGY = "cta_follow"


class CtaFollowStrategy:
    """Avatar, handle and the CTA goal's sentence in large type."""

    strategy_name = CTA_FOLLOW_STRATEGY
    display_name = "CTA Follow"
    supported_slide_types = frozenset({"cta"})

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
        language = str(opts.get("language", LANGUAGE_PT))
        total_slides = int(str(opts.get("total_slides", 0)))
        identity = slide_identity(project)
        sentence_html = _render_inline(closing_line(slide, project, language))
        counter = format_slide_counter(str(slide.get("number", "")), total_slides)
        return f"""\
  <div class="pov-solid"></div>
  <div class="slide-content slide-closing pov-cta">
    <div class="closing-card creator-card pov-cta-card">
      <div class="slide-number">{counter}</div>
      <p class="pov-cta-sentence">{sentence_html}</p>{_avatar_html(identity)}
      <div class="closing-name">{html.escape(identity.name, quote=True)}</div>
      <div class="closing-handle">{handle_html(project)}</div>{_website_html(identity)}
    </div>
  </div>"""


def _avatar_html(identity: SlideIdentity) -> str:
    """The avatar block with its leading line break, or nothing."""
    if identity.avatar_src is None:
        return ""
    src = html.escape(identity.avatar_src, quote=True)
    name = html.escape(identity.name, quote=True)
    return f'\n      <div class="closing-avatar"><img src="{src}" alt="{name}" /></div>'


def _website_html(identity: SlideIdentity) -> str:
    """The website line with its leading line break, or nothing."""
    if identity.website is None:
        return ""
    site = html.escape(identity.website, quote=True)
    return f'\n      <div class="pov-cta-website">{site}</div>'


__all__ = ["CTA_FOLLOW_STRATEGY", "CtaFollowStrategy"]
