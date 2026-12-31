"""The first slide: the shop is closed, with a note on its shutter to read."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    first_that_fits,
    fit,
)

from .front import (
    OPENING_GAP,
    Box,
    door_plate,
    inner,
    opening,
    panel,
    sign_over,
    slats,
)
from .lettering import CLOSED, Line, plate_word, written
from .scene import Parts, shop, ware_on
from .street import FOOT
from .wares import Spot, stand

_TITLE = Room(320, 0)
_WIDE, _PAD, _GAP = 800, 38, 18
_STANDS = 1244
_PLATE, _THING_LEFT = 268, 64


@dataclass(frozen=True)
class _Note:
    """A sheet of paper with the texts under the heading, in somebody's hand."""

    body: Line
    extra: Line

    @property
    def height(self) -> float:
        between = _GAP if self.body.height and self.extra.height else 0
        return self.body.height + between + self.extra.height + 2 * _PAD

    @property
    def fits(self) -> bool:
        return self.body.laid.fits and self.extra.laid.fits

    @property
    def is_empty(self) -> bool:
        return not (self.body.text or self.extra.text)

    def sheet(self, top: float) -> str:
        """The paper from ``top`` on and the two pieces of tape that hold it."""
        if self.is_empty:
            return ""
        box = Box(540 - _WIDE / 2, top, 540 + _WIDE / 2, top + self.height)
        return panel(box, "paper edge-line", 1) + "".join(
            panel(Box(x, top - 24, x + 112, top + 26), "sun edge-line thin", turn)
            for x, turn in ((box.left + 44, 1), (box.right - 156, 4))
        )

    def texts(self, top: float) -> str:
        """The words on a sheet that begins at ``top``."""
        if self.is_empty:
            return ""
        left, wide = 540 - _WIDE / 2 + _PAD, _WIDE - 2 * _PAD
        under = top + self.height - _PAD - self.extra.height
        return self.body.at(left, top + _PAD, wide) + self.extra.at(left, under, wide)


def _note(slide: FamilySlide, tall: float) -> _Note:
    """The note in ``tall`` pixels; its first text gets most of them."""
    wide, room = _WIDE - 2 * _PAD, tall - 2 * _PAD
    extra = fit(slide.extra, written(56), Room(wide, room * 0.4))
    left = room - extra.height - (_GAP if extra.lines else 0)
    body = fit(slide.body, written(96), Room(wide, left))
    return _Note(
        Line(slide.body, Look("p", "hand words", body.size), body),
        Line(slide.extra, Look("p", "hand extra", extra.size), extra),
    )


def _before_it(slide: FamilySlide, spot: Spot) -> tuple[str, str]:
    """The thing of the shop at the left, and the plate that says it is closed."""
    ware = ware_on(slide)
    thing = stand(ware, replace(spot, middle=_THING_LEFT + spot.size(ware)[0] / 2))
    place = Place(1002 - _PLATE - 26, FOOT - 170, _PLATE)
    return thing, door_plate(plate_word(CLOSED, slide.language), place)


def _closed(slide: FamilySlide, ware_room: float) -> DrawnSlide:
    """The shutter down, the note on it and the thing of the shop before it."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + OPENING_GAP
    glass, spot = inner(top), Spot(0, _STANDS, 640, ware_room)
    high = _STANDS - spot.size(ware_on(slide))[1] if ware_room else FOOT
    free = high - glass.top - 70
    note = _note(slide, free - 20)
    begin = glass.top + 46 + max(0.0, (free - note.height) / 2)
    thing, plate = _before_it(slide, spot) if ware_room else ("", "")
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "pale") + slats(glass),
        note.sheet(begin) + thing,
        sign.texts() + plate + note.texts(begin),
        sign.fits and note.fits,
    )
    return shop(slide, "porta-fechada", parts)


def _with_photo(slide: FamilySlide, least: float) -> DrawnSlide:
    """The photo in the window, and the note under it."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + OPENING_GAP
    note = _note(slide, FOOT - 40 - inner(top).top - least)
    begin = FOOT - 34 - note.height
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "night"),
        note.sheet(begin),
        sign.texts() + note.texts(begin),
        sign.fits and note.fits,
        begin,
        is_narrow=True,
    )
    return shop(slide, "vitrine-com-foto", parts)


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The closed shop, or the photo in its window where there is one."""
    ways = (
        [partial(_with_photo, least=least) for least in (400, 250, 110)]
        if slide.picture
        else [partial(_closed, ware_room=room) for room in (370, 290, 0)]
    )
    return first_that_fits(slide, ways)


__all__ = ["draw_cover"]
