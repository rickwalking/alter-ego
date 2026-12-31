"""The title and the text in the sky over a list."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    FamilySlide,
    Place,
    Room,
    SetText,
    fit,
)

from .lettering import MARGIN, TOP, WIDTH, Setting, fat, plain, title
from .ridge import deepest

_GAP, _CLEAR = 22, 34


@dataclass(frozen=True)
class Head:
    """Both texts at their sizes, one under the other."""

    title: SetText
    body: SetText

    @property
    def under(self) -> float:
        return TOP + self.title.height + _GAP

    @property
    def end(self) -> float:
        """Where the last of them ends."""
        return self.under + self.body.height if self.body.lines else self.under - _GAP

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    def drawn(self, slide: FamilySlide) -> str:
        """The texts, from the top of the slide."""
        under = Place(MARGIN, self.under, WIDTH)
        body = Setting(self.body, under, "plain words high").drawn(slide.body, "p")
        return title(slide.heading, self.title, Place(MARGIN, TOP, WIDTH)) + body


_SIZES = ((116, 345), (96, 300), (72, 220), (54, 190))
_ALONE = (168, 440)
"""The largest title and its room; one without a text under it has more."""


def _lay_head(slide: FamilySlide, end: float) -> Head:
    """The largest title at which both texts end over ``end``."""
    room = end - TOP
    for size, tall in _SIZES if slide.body else (_ALONE, *_SIZES):
        laid = fit(slide.heading, fat(size), Room(WIDTH, min(tall, room)))
        rest = room - laid.height - _GAP
        body = fit(slide.body, plain(44), Room(WIDTH, max(rest, 1)))
        if laid.fits and body.fits:
            break
    return Head(laid, body)


@dataclass(frozen=True)
class Share:
    """What the ground of a slide needs: its foot, its least height and its photo's."""

    foot: float
    least: float
    photo: float


def lay_sky(slide: FamilySlide, share: Share) -> tuple[Head, float]:
    """The texts of the sky, and how much of the slide is left for the list."""
    foot, least, photo = share.foot, share.least, share.photo
    head = _lay_head(slide, foot - least - photo - 2 * _CLEAR)
    start = min(max(head.end + _CLEAR, deepest(slide.number)) + _CLEAR, foot - least)
    return head, foot - photo - max(start - photo, head.end + 2 * _CLEAR)


__all__ = ["Head", "Share", "lay_sky"]
