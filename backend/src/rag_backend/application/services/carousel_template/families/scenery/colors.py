"""The colours that a drawn scene takes from a company, whatever the scene is."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import (
    BLACK,
    READABLE,
    WHITE,
    Brand,
    Rule,
    are_alike,
    away_from,
    lighter,
    mixed,
    most_like,
    moved,
)

_TINT = 0.78
"""How much white is in the tint of a dark colour."""

_VIVID, _VIVID_FROM_PAPER = 120, 1.2
"""How far from the paper a vivid colour is, and the contrast that is enough for it."""


def light_paper(brand: Brand) -> str:
    """The light ground, white enough to read the dark colour as the company has it."""
    paper, is_read = lighter(brand.paper, 0.86), away_from({brand.deep: READABLE})
    return moved(paper, WHITE, is_read) if is_read(WHITE) else paper


def loud_color(brand: Brand, night: str, is_seen: Rule) -> str:
    """The accent as the company gave it, or what is seen and looks most like it.

    The profile of a company made in the studio holds shades of its accent too, which
    are for the texts of another design: ``own`` is the one that was chosen.
    """
    grey = mixed(night, WHITE, 0.6)
    others = (brand.accent, brand.bright, brand.pale)
    shades = (moved(brand.own, towards, is_seen) for towards in (BLACK, grey))
    seen = [each for each in (*shades, *others) if is_seen(each)]
    return most_like(brand.own, seen) or moved(brand.accent, grey, is_seen)


def seen_between(paper: str, night: str, least: tuple[float, float]) -> Rule:
    """Whether a colour has the ``least`` contrast with the light and the dark ground.

    A vivid one, as a yellow, is told from white by its hue and needs less.
    """
    from_paper, from_night = least
    is_apart = away_from({paper: from_paper, night: from_night})
    is_near = away_from({paper: _VIVID_FROM_PAPER, night: from_night})
    return lambda color: (
        is_apart(color) or (is_near(color) and not are_alike(color, paper, _VIVID))
    )


def soft_color(brand: Brand, loud: str) -> str:
    """The soft light colour; a tint of the dark one where it looks like ``loud``."""
    is_new = not are_alike(brand.pale, loud)
    return brand.pale if is_new else mixed(brand.deep, WHITE, _TINT)


__all__ = ["light_paper", "loud_color", "seen_between", "soft_color"]
