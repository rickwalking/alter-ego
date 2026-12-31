"""The colours that a drawn scene takes from a company, whatever the scene is."""

from __future__ import annotations

from collections.abc import Callable

from rag_backend.application.services.carousel_template.families.kit import (
    READABLE,
    WHITE,
    Brand,
    away_from,
    lighter,
    mixed,
    moved,
)


def light_paper(brand: Brand) -> str:
    """The light ground, white enough to read the dark colour as the company has it."""
    paper, is_read = lighter(brand.paper, 0.86), away_from({brand.deep: READABLE})
    return moved(paper, WHITE, is_read) if is_read(WHITE) else paper


def loud_color(brand: Brand, night: str, is_seen: Callable[[str], bool]) -> str:
    """The loud colour as the company has it, if ``is_seen`` says it stands out."""
    offered = (brand.accent, brand.bright, brand.pale)
    found = next((each for each in offered if is_seen(each)), None)
    return found or moved(brand.accent, mixed(night, WHITE, 0.6), is_seen)


__all__ = ["light_paper", "loud_color"]
