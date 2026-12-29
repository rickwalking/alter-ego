"""Shared markup for the "Ponto de Vista" layouts (ADR-0021).

A solid palette background with a subtle texture, under the slide's picture when its
contract makes one, the standard ``.slide-presentation`` /
``.slide-presentation-copy`` / ``.slide-footer`` regions, the slide counter and a
footer with the handle.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.identity import (
    handle_with_at,
    slide_identity,
)
from rag_backend.application.services.carousel_template.lower_third_shell import (
    render_slide_artwork,
)
from rag_backend.application.services.carousel_template.slide_number import (
    format_slide_counter,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols.carousel import _RenderOptions


@dataclass(frozen=True)
class PovShellConfig:
    """One POV slide: its number, deck size, copy and optional extras."""

    slide_number: str | int
    total_slides: int
    copy_inner_html: str
    layout: str
    background_html: str = ""
    footer_extra_html: str = ""
    include_counter: bool = True
    show_picture: bool = False
    picture_alt: str = ""


def handle_html(project: CarouselProject) -> str:
    """The creator handle with ``@``, escaped."""
    return html.escape(handle_with_at(slide_identity(project).handle), quote=True)


def _handle_mark(project: CarouselProject) -> str:
    """The handle at the foot of the slide; nothing when its author has none."""
    handle = handle_html(project)
    return f'<span class="pov-handle">{handle}</span>' if handle else "<span></span>"


def _background(config: PovShellConfig) -> str:
    if not config.show_picture:
        return config.background_html
    picture = render_slide_artwork(config.slide_number, alt=config.picture_alt)
    return f'{picture}\n  <div class="slide-overlay"></div>'


def has_full_picture(options: _RenderOptions | None) -> bool:
    """Whether the slide being rendered has a picture behind its text."""
    opts = options or {}
    return opts.get("full_picture", False) and opts.get("artwork", False)


def render_pov_shell(config: PovShellConfig, project: CarouselProject) -> str:
    """The solid-background POV slide with the standard presentation regions."""
    counter = ""
    if config.include_counter:
        label = format_slide_counter(config.slide_number, config.total_slides)
        counter = f'<div class="slide-hero-number">{label}</div>'
    return (
        f'  <div class="pov-solid"></div>\n'
        f"  {_background(config)}\n"
        f'  <section class="slide-presentation pov-presentation" '
        f'data-layout="{config.layout}">\n'
        f'    <div class="slide-presentation-copy pov-copy">\n'
        f"      {counter}\n"
        f"      {config.copy_inner_html}\n"
        f"    </div>\n"
        f'    <div class="slide-footer pov-footer">'
        f"{_handle_mark(project)}"
        f"{config.footer_extra_html}</div>\n"
        f"  </section>"
    )


__all__ = ["PovShellConfig", "handle_html", "has_full_picture", "render_pov_shell"]
