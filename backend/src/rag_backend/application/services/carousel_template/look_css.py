"""Draw the look a person gave a slide, over any template with a picture.

The rules name the slide by its number and repeat the name, so they win over the
template and over the export, whatever comes later in the page. ``--px`` is one
pixel of the 1080x1350 file, as in the full-picture look.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence

from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_PAGE_WIDTH,
)
from rag_backend.application.services.carousel_template.item_colors import item_colors
from rag_backend.application.services.carousel_template.moved_parts import (
    moved_style,
    picture_moves,
)
from rag_backend.application.services.carousel_template.readable_color import (
    DARK_INK,
    READABLE,
    ShadedPicture,
    best_ink,
    faded,
)
from rag_backend.application.services.carousel_template.slide_colors import (
    BOXES,
    ICONS,
    ON_ACCENT,
    neon_names,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    surface_css_vars,
)
from rag_backend.domain.constants import LANGUAGE_EN
from rag_backend.domain.models.slide_look import (
    Backdrop,
    Colors,
    Label,
    PhotoCredit,
    Shade,
    SlideLook,
)

LOOK_ATTRIBUTE = "data-look"
_COPY_START = re.compile(r'(<div class="slide-presentation-copy[^"]*">)')
_PICTURES = (
    ".slide-artwork",
    ".pov-hook-photo",
    ".slide-1-bg-img",
    ".slide-hero-bg-img",
)
_GROUNDS = (".slide-artwork", ".pov-solid", ".slide-1-bg-img", ".slide-hero-bg-img")
_PICTURE_SOURCE = re.compile(
    rf'(<div class="(?:{"|".join(each[1:] for each in _PICTURES)})">\s*<img src=")[^"]+'
)
NO_PICTURE = (
    "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="
)
"""An empty picture: it takes a place without a file."""
_LIGHT_SIDE, _DARK_SIDE = "#ffffff", "#000000"
_CREDIT, _CREDIT_EN = "Foto: {} · {} (editada)", "Photo: {} · {} (edited)"
_PUBLIC_DOMAIN, _PUBLIC_DOMAIN_PT = "Public domain", "domínio público"
_UNCHANGED = 100
_PLAIN_FOCUS = (50, 25)
_BLUR_GROWTH = 0.004
"""How much larger a blurred picture is drawn, per pixel, to hide its soft edges."""

_SCALE = """
  [data-look] {{ --px: 0.4px; }}
  @media (min-width: {page}px) {{ [data-look] {{ --px: 1px; }} }}
  @media (min-width: {hd}px) {{ [data-look] {{ --px: 2px; }} }}
  .ig-slide:has(> [data-look]) {{ border: 0; }}
  .look-label {{
    display: inline-block;
    width: fit-content;
    max-width: 100%;
    margin-bottom: calc(20 * var(--px));
    padding: calc(10 * var(--px)) calc(22 * var(--px));
    font-size: calc(38 * var(--px));
    font-weight: 800;
    line-height: 1.1;
    text-transform: uppercase;
  }}
  .look-credit {{
    position: absolute;
    top: calc(130 * var(--px));
    right: calc(10 * var(--px));
    z-index: 3;
    padding: calc(12 * var(--px)) calc(5 * var(--px));
    background: rgba(0, 0, 0, 0.72);
    color: #ffffff;
    font-family: Arial, sans-serif;
    font-size: calc(20 * var(--px));
    font-weight: 400;
    letter-spacing: normal;
    line-height: 1.2;
    text-transform: none;
    white-space: nowrap;
    writing-mode: vertical-rl;
    transform: rotate(180deg);
  }}
  [data-look]:has(.look-label) .s1-badge {{ display: none; }}
  [data-look] :has(> [data-align="center"]) {{ margin-inline: auto !important; }}
  [data-look] :has(> [data-align="right"]) {{ margin-left: auto !important; }}
"""


def _rule(slide: int, targets: Sequence[str], body: str) -> str:
    name = f'[{LOOK_ATTRIBUTE}="{slide}"]' * 3
    return f"  {', '.join(f'{name} {each}'.strip() for each in targets)} {{ {body} }}\n"


def _images(suffix: str) -> list[str]:
    return [f"{each}{suffix}" for each in _PICTURES]


def _filters(backdrop: Backdrop) -> str:
    """The filters that change something, or nothing."""
    given = {
        "brightness": backdrop.brightness,
        "contrast": backdrop.contrast,
        "saturate": backdrop.saturation,
    }
    found = [
        f"{name}({value}%)" for name, value in given.items() if value != _UNCHANGED
    ]
    if backdrop.blur:
        found.append(f"blur(calc({backdrop.blur} * var(--px)))")
    return f"filter: {' '.join(found)} !important;" if found else ""


def _picture_rules(slide: int, backdrop: Backdrop) -> str:
    moved = backdrop.focus_x is not None or backdrop.focus_y is not None
    across, down = (
        plain if given is None else given
        for given, plain in zip(
            (backdrop.focus_x, backdrop.focus_y), _PLAIN_FOCUS, strict=True
        )
    )
    scale = backdrop.zoom / 100 * (1 + backdrop.blur * _BLUR_GROWTH)
    body = [
        f"object-position: {across}% {down}% !important;" if moved else "",
        f"transform-origin: {across}% {down}%; transform: scale({scale:.4g});"
        if scale != 1
        else "",
        _filters(backdrop),
    ]
    rules = ""
    if any(body):
        rules = _rule(slide, _images(" img"), " ".join(each for each in body if each))
    if backdrop.effect == "dots":
        size = "calc(14 * var(--px))"
        rules += _rule(
            slide,
            _images("::before"),
            'content: ""; position: absolute; inset: 0; z-index: 1; '
            "background: radial-gradient(circle, transparent 38%, #000 46%) "
            f"0 0 / {size} {size};",
        )
    return rules


def _readable_on(color: str, colors: Sequence[str], ink: str) -> str:
    for ground in colors:
        color = ShadedPicture(ground, 1.0, ink).readable(color, READABLE)
    return color


def _ink_rules(slide: int, colors: Sequence[str], theme: Mapping[str, str]) -> str:
    """The deck's palette, moved as far as its texts need on these colours."""
    ink = best_ink(colors)
    side = _LIGHT_SIDE if ink == DARK_INK else _DARK_SIDE
    surface = surface_css_vars({"background": side})
    accent = _readable_on(theme["accent"], colors, ink)
    primary = _readable_on(theme["primary"], colors, ink)
    names = {
        "--bg": colors[-1],
        "--text": ink,
        "--text-60": faded(ink, 88),
        "--text-55": faded(ink, 84),
        "--text-48": faded(ink, 84),
        "--text-06": surface["text_06"],
        "--card-bg-1": surface["card_bg_1"],
        "--card-bg-2": surface["card_bg_2"],
        "--item-bg": surface["text_06"],
        "--shade": "transparent",
        "--accent": accent,
        "--title-accent": accent,
        "--text-accent": accent,
        "--primary": primary,
        "--number": primary,
    }
    body = " ".join(f"{name}: {value};" for name, value in names.items())
    return _rule(slide, ("",), f"{body} color: {ink};")


def _ground_rules(slide: int, backdrop: Backdrop, theme: Mapping[str, str]) -> str:
    """A colour or two in the place of the picture, and texts that show on them.

    A slide can start between two pixels, so the colour also goes just around it.
    """
    flat = backdrop.source == "flat"
    colors = [backdrop.color] if flat else [backdrop.color, backdrop.color_to]
    ground = (
        backdrop.color
        if flat
        else f"linear-gradient({backdrop.angle}deg, {', '.join(colors)})"
    )
    edge = f'  .ig-slide:has(> [{LOOK_ATTRIBUTE}="{slide}"])'
    return (
        f"{edge} {{ outline: 2px solid {backdrop.color}; }}\n"
        + _rule(slide, _GROUNDS, f"background: {ground} !important;")
        + _rule(slide, _images(" img"), "visibility: hidden !important;")
        + _no_own_shade(slide)
        + _ink_rules(slide, colors, theme)
    )


def _no_own_shade(slide: int) -> str:
    return _rule(
        slide,
        (".slide-presentation-copy::before", ".pov-hook-photo::after"),
        "content: none !important;",
    ) + _rule(
        slide,
        (".slide-overlay", ".slide-1-bg-gradient", ".slide-hero-bg-gradient"),
        "background: none !important;",
    )


def _shade_rules(slide: int, shade: Shade) -> str:
    first, last = sorted((shade.start, shade.end))
    fade = (
        f"linear-gradient({shade.angle}deg, {faded(shade.color, 0)} {first}%, "
        f"{faded(shade.color, shade.strength)} {last}%)"
    )
    return _no_own_shade(slide) + _rule(
        slide,
        (".slide-presentation::before",),
        'content: ""; position: absolute; inset: 0; z-index: -1; '
        f"background: {fade}; pointer-events: none;",
    )


def _label_rules(slide: int, label: Label) -> str:
    ink = best_ink([label.color])
    return _rule(slide, (".look-label",), f"background: {label.color}; color: {ink};")


def _color_rules(slide: int, colors: Colors) -> str:
    """The palette of one slide as a person set it; the check says what hides a text."""
    names = "".join(f"{name}: {value}; " for name, value in neon_names(colors).items())
    css = _rule(slide, ("",), names.rstrip()) if names else ""
    if colors.text is not None:
        css += _rule(slide, ("",), f"color: {colors.text};")
    if colors.boxes is not None:
        css += _rule(slide, BOXES, f"background: {colors.boxes} !important;")
    if colors.accent is not None:
        edge = f"border-color: {faded(colors.accent, 30)} !important;"
        ink = best_ink([colors.accent])
        filled = f"background: {colors.accent} !important; color: {ink} !important;"
        css += (
            _rule(slide, BOXES, edge)
            + _rule(slide, ICONS, f"color: {colors.accent} !important;")
            + _rule(slide, ON_ACCENT, filled)
        )
    return css


def _slide_rules(slide: int, look: SlideLook, theme: Mapping[str, str]) -> str:
    css = ""
    if look.backdrop is not None and look.backdrop.source == "picture":
        css += _picture_rules(slide, look.backdrop)
    elif look.backdrop is not None:
        css += _ground_rules(slide, look.backdrop, theme)
    if look.shade is not None:
        css += _shade_rules(slide, look.shade)
    if look.label is not None:
        css += _label_rules(slide, look.label)
    if look.colors is not None:
        css += _color_rules(slide, look.colors)
    name = f'[{LOOK_ATTRIBUTE}="{slide}"]' * 3
    return css + item_colors(name, look.parts, on_paper=False)


def look_style(slide: int, look: SlideLook | None, theme: Mapping[str, str]) -> str:
    """The stylesheet a styled slide carries; nothing for any other slide.

    It travels with the slide, so a page that shows another version of the slide keeps
    everything else.
    """
    if look is None:
        return ""
    scale = _SCALE.format(page=EXPORT_PAGE_WIDTH, hd=EXPORT_PAGE_WIDTH * 2)
    name = f'[{LOOK_ATTRIBUTE}="{slide}"]' * 3
    return (
        f"<style>{scale}{_slide_rules(slide, look, theme)}</style>"
        f"{moved_style(picture_moves(name, look.moves))}"
    )


def styled_markup(inner: str, look: SlideLook | None, language: str) -> str:
    """The slide's markup with its label, the chosen picture and who took it.

    A picture nobody would see is left out.
    """
    if look is None:
        return inner
    shown = NO_PICTURE if look.hides_picture else look.picture_file
    if shown is not None:
        inner = _PICTURE_SOURCE.sub(rf"\g<1>{shown}", inner)
    credit = _credit(look.shown_credit, language)
    return _with_label(inner, look.label, language) + credit


def _credit(credit: PhotoCredit | None, language: str) -> str:
    """The author and the licence of a photo of others, along the side of the slide."""
    if credit is None:
        return ""
    english, licence = language == LANGUAGE_EN, credit.licence
    if licence == _PUBLIC_DOMAIN:
        licence = licence.lower() if english else _PUBLIC_DOMAIN_PT
    words = (_CREDIT_EN if english else _CREDIT).format(credit.author, licence)
    return f'\n  <div class="look-credit">{html.escape(words)}</div>'


def _with_label(inner: str, label: Label | None, language: str) -> str:
    """The markup with the label above the title."""
    words = "" if label is None else label.en if language == LANGUAGE_EN else label.pt
    if not words:
        return inner
    block = f'<div class="look-label">{html.escape(words)}</div>'
    return _COPY_START.sub(lambda found: f"{found[1]}\n      {block}", inner, count=1)


__all__ = ["LOOK_ATTRIBUTE", "NO_PICTURE", "look_style", "styled_markup"]
