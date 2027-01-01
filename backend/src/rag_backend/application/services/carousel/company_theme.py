"""The colours the generated pictures of a company are asked for in."""

from __future__ import annotations

from datetime import UTC, datetime

from rag_backend.application.services.carousel_template.families.brand import (
    WHITE,
    brand_of,
    darker,
    moved,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    relative_luminance,
)
from rag_backend.domain.constants import (
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_PHOTO_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
)
from rag_backend.domain.constants.palette_types import PaletteMode
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile

_ON_PAPER = frozenset({
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_PHOTO_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
})
"""The styles that lie on a light ground; the others are made for a dark one."""

_LIGHT_GROUND, _DARK_GROUND = 0.6, 0.12
"""How light a ground is at least, and how light a dark one is at most."""


def _light_ground(color: str) -> str:
    return moved(color, WHITE, lambda each: relative_luminance(each) >= _LIGHT_GROUND)


def freeze_company_theme(project: CarouselProject) -> None:
    """Keep the company's own colours on a carousel that gets generated pictures.

    Any other carousel is left alone: its colours are found when they are needed.
    """
    profile, brand = carousel_profile(project), brand_of(project)
    if profile.visual.pictures is None or brand is None:
        return
    light = project.image_style in _ON_PAPER
    mode = PaletteMode.LIGHT if light else PaletteMode.DARK
    primary, accent, background = (
        (brand.deep, brand.own, _light_ground(brand.paper))
        if light
        else (brand.bright, brand.accent, darker(brand.deep, _DARK_GROUND))
    )
    project.theme_snapshot = {
        "primary": primary,
        "accent": accent,
        "background": background,
        "mode": mode.value,
        "resolved_ref": profile.key,
        "resolved_at": datetime.now(UTC).isoformat(),
    }


__all__ = ["freeze_company_theme"]
