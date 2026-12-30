"""Full HTML carousel template with Neon Shell v2.0 inline CSS."""

import html as html_module
from dataclasses import dataclass

from rag_backend.application.services.carousel.image_artwork import (
    takes_full_pictures,
)
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.added_parts import added_markup
from rag_backend.application.services.carousel_template.cover_credit import (
    cover_photo_credit,
)
from rag_backend.application.services.carousel_template.css.full_picture import (
    FULL_PICTURE_CLASS,
    full_picture_css,
)
from rag_backend.application.services.carousel_template.css.styles import (
    get_neon_shell_css,
)
from rag_backend.application.services.carousel_template.etiqueta import (
    render_etiqueta_deck,
)
from rag_backend.application.services.carousel_template.families.deck import (
    FamilyDeck,
    render_family_deck,
)
from rag_backend.application.services.carousel_template.families.registry import (
    family_of,
)
from rag_backend.application.services.carousel_template.helpers import (
    _build_watermark_html,
)
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.application.services.carousel_template.look_css import (
    LOOK_ATTRIBUTE,
    credit_line,
    look_style,
    styled_markup,
)
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.application.services.carousel_template.role_layouts import (
    deck_artwork_slides,
    pov_slide_strategies,
    quote_card_strategy,
)
from rag_backend.application.services.carousel_template.slides import (
    _render_closing_slide,
    _render_content_slide,
    _render_cta_slide,
    _render_intro_slide,
    _render_summary_slide,
)
from rag_backend.application.services.carousel_template.source_line import (
    with_source_line,
)
from rag_backend.application.services.carousel_template.strategies.cover_card import (
    cover_card_strategy,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
)
from rag_backend.domain.constants import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CTA,
    SLIDE_TYPE_INTRO,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import SlideLook
from rag_backend.domain.protocols.carousel import _RenderOptions
from rag_backend.modules.business_profile import carousel_profile

_FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900'
    '&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">'
)

_FIRST_SLIDE_NUMBER = "1"


__all__ = [
    "_wrap_slide",
    "build_carousel_html",
]


def _build_slide_counter(total: int, current: int) -> str:
    """Build slide counter dot navigation matching reference."""
    dots = ""
    for i in range(1, total + 1):
        if i < current:
            cls = "counter-dot past"
        elif i == current:
            cls = "counter-dot active"
        else:
            cls = "counter-dot"
        dots += f'<span class="{cls}"></span>'
    return (
        f'<div class="slide-counter">'
        f'<div class="counter-dots">{dots}</div>'
        f'<span class="counter-label">{current}/{total}</span>'
        f"</div>"
    )


def _build_action_bar() -> str:
    """Build Instagram-style action bar with inline SVGs matching reference."""
    heart = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"/>'
        "</svg>"
    )
    comment = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'
        "</svg>"
    )
    share = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/>'
        '<polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/>'
        "</svg>"
    )
    save = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>'
        "</svg>"
    )
    return (
        f'<div class="action-bar">'
        f'<button class="action-btn" aria-label="Curtir">{heart}</button>'
        f'<button class="action-btn" aria-label="Comentar">{comment}</button>'
        f'<button class="action-btn" aria-label="Compartilhar">{share}</button>'
        f'<button class="action-btn action-save" aria-label="Salvar">{save}</button>'
        f"</div>"
    )


def _build_caption_html(
    project: CarouselProject, *, language: str | None = None
) -> str:
    """Build caption HTML if caption is present.

    ``project.caption`` is sourced from the canonical
    ``blog_posts.distribution`` home — the carousel repository overlays it onto the
    entity on load, so this render reads the canonical caption (not the embedded
    ``carousel_projects.caption`` column). ``project.caption_en`` is intentionally
    left on the embedded column (write-dead; its migration is tracked separately).
    """
    from rag_backend.domain.constants import LANGUAGE_EN

    caption = project.caption
    if language == LANGUAGE_EN and project.caption_en:
        caption = project.caption_en
    if not caption:
        return ""
    esc = html_module.escape
    author = project.creator_name or slide_identity(project).handle
    signed = f"<strong>{esc(author, quote=True)}</strong> " if author else ""
    hashtags = ""
    words = caption.split()
    hashtag_words = [w for w in words if w.startswith("#")]
    if hashtag_words:
        hashtags = f'<div class="caption-hashtags">{" ".join(hashtag_words)}</div>'
    return f'<div class="caption">{signed}{esc(caption, quote=True)}{hashtags}</div>'


@dataclass(frozen=True)
class SlideWrapContext:
    """Input bundle for wrapping a single slide."""

    inner_html: str
    slide_num: int
    total_slides: int
    watermark_html: str
    include_action_bar: bool = False
    caption_html: str = ""
    include_watermark: bool = True
    look_style: str = ""


def _wrap_slide(ctx: SlideWrapContext) -> str:
    """Wrap slide content in Neon Shell v2.0 structure."""
    counter = _build_slide_counter(ctx.total_slides, ctx.slide_num)
    action_bar = _build_action_bar() if ctx.include_action_bar else ""
    watermark = ctx.watermark_html if ctx.include_watermark else ""
    look = f' {LOOK_ATTRIBUTE}="{ctx.slide_num}"' if ctx.look_style else ""
    return (
        f'<div class="ig-post">{ctx.look_style}'
        f'<div class="ig-slide">'
        f'<div class="ig-slide-inner"{look}>'
        f"{ctx.inner_html}"
        f"{watermark}"
        f"</div>"
        f"{counter}"
        f"{action_bar}"
        f"{ctx.caption_html}"
        f"</div></div>"
    )


def _drawn_by_another(deck: FamilyDeck) -> str | None:
    """The page of a design family or of ``etiqueta``; None where neither draws it."""
    family = family_of(deck.project)
    if family is not None:
        return render_family_deck(family, deck)
    if carousel_profile(deck.project).visual.template == TEMPLATE_ETIQUETA:
        return render_etiqueta_deck(deck.project, deck.slides, deck.language)
    return None


def build_carousel_html(
    project: CarouselProject,
    slides: list[SlideDict],
    theme: dict[str, str],
    design_overrides: str | None = None,
    language: str | None = None,
    strategy_registry: SlideLayoutRegistry | None = None,
    strategy_name: str | None = None,
) -> str:
    """Build full Neon Shell v2.0 HTML carousel.

    When ``strategy_registry`` is provided, uses it to dispatch slide
    rendering to the appropriate SlideLayoutStrategy. Falls back to the
    legacy ``_render_*_slide`` functions when no registry is given.

    POV decks pick a layout per role, and a role contract (Radar IA v4) illustrates only
    some slides. A profile that selects another template is drawn by that template, and
    a carousel made with a design family by that family, whatever its profile.
    """
    lang = language or project.language
    other = _drawn_by_another(FamilyDeck(project, slides, lang))
    if other is not None:
        return other
    total_slides = len(slides)
    watermark_html = _build_watermark_html(project)
    caption_html = _build_caption_html(project, language=lang)

    slides_html = ""
    role_layouts = pov_slide_strategies(project, total_slides)
    artwork = deck_artwork_slides(project, total_slides)
    full_picture = takes_full_pictures(project)
    for slide in slides:
        slide_type = slide["type"]
        is_first_or_last = slide["number"] in {_FIRST_SLIDE_NUMBER, str(total_slides)}

        if strategy_registry is not None:
            effective_strategy = (
                quote_card_strategy(project, slide)
                or cover_card_strategy(project, slide)
                or role_layouts.get(int(slide["number"]))
                or (strategy_name or project.slide_layout_strategy)
            )
            strategy = strategy_registry.find_for_slide(
                slide_type,
                preferred=effective_strategy,
                slide=slide,
            )  # type: ignore[arg-type]
            inner = strategy.render(
                slide,
                project,
                theme,
                options=_RenderOptions(
                    total_slides=total_slides,
                    language=lang,
                    artwork=artwork is None or int(slide["number"]) in artwork,
                    full_picture=full_picture,
                ),
            )
        elif slide_type == SLIDE_TYPE_INTRO:
            inner = _render_intro_slide(slide, project, theme)
        elif slide_type == SLIDE_TYPE_SUMMARY:
            inner = _render_summary_slide(
                slide, theme, total_slides, watermark_html=watermark_html
            )
        elif slide_type == SLIDE_TYPE_CLOSING:
            inner = _render_closing_slide(
                slide, theme, total_slides, watermark_html=watermark_html
            )
        elif slide_type == SLIDE_TYPE_CTA:
            inner = _render_cta_slide(slide, theme, lang, total_slides, project=project)
        else:
            inner = _render_content_slide(
                slide, theme, total_slides, watermark_html=watermark_html
            )

        photo = cover_photo_credit(project, slide)
        look = drawn_look(slide) or (SlideLook() if photo else None)
        inner = with_source_line(inner, slide, lang) + credit_line(photo, lang)
        slides_html += _wrap_slide(
            SlideWrapContext(
                inner_html=styled_markup(inner, look, lang) + added_markup(slide),
                slide_num=int(slide["number"]),
                total_slides=total_slides,
                watermark_html=watermark_html,
                include_action_bar=is_first_or_last,
                caption_html=caption_html if is_first_or_last else "",
                include_watermark=False,
                look_style=look_style(int(slide["number"]), look, theme),
            ),
        )

    if design_overrides:
        stripped = design_overrides.strip()
        override_block = f"\n  /* design overrides */\n  {stripped}\n"
    else:
        override_block = ""

    css = get_neon_shell_css(theme)
    page_class = "dark"
    if full_picture:
        css += full_picture_css(theme)
        page_class = f"{page_class} {FULL_PICTURE_CLASS}"

    esc = html_module.escape
    title_text = esc(project.title or project.topic, quote=True)
    slide_count_text = esc(f"{total_slides} slides", quote=True)
    lang_attr = esc(lang, quote=True)
    niche_text = esc(project.niche, quote=True)

    return f"""<!DOCTYPE html>
<html class="{page_class}" lang="{lang_attr}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_text} - Instagram Carousel</title>
{_FONTS_LINK}
<style>
{css}
{override_block}
</style>
</head>
<body>
<div class="grid-bg" aria-hidden="true">
  <div class="grid-bg-inner"></div>
</div>
<div class="page-header">
  <h1>{title_text}</h1>
  <div class="sub">{niche_text} &middot; {slide_count_text}</div>
</div>
<div class="feed">
{slides_html}
</div>
</body>
</html>"""
