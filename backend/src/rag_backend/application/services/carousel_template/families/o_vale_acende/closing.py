"""The last slide: dawn, a house with every window lit, and who lives there."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    credit_place,
    drawing,
    first_that_fits,
    fit,
    floor_of,
    label_slot,
    logo,
    notice_strip,
    portrait,
    signed_line,
    text_block,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Building,
    Stand,
    drawn,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import Busy
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)

from .lettering import MARGIN, WIDTH, plain, serif
from .valley import FOOT, View, ground

_TOP, _GAP = 118, 14
_FACE = 168
_ADDRESS = 24
"""A very long address may be smaller than a text to read."""


@dataclass(frozen=True)
class _Signed:
    """The signature in a column on the hill: its texts from the foot upwards."""

    markup: str
    top: float
    fits: bool


def _signature(slide: FamilySlide, foot: float, room: Room) -> _Signed:
    """Name, account and site in ``room``, each only where it is known."""
    identity = slide.identity or NOBODY
    markup, top, fits = "", foot, True
    lines = (
        ("plain site", identity.website or "", plain(38, _ADDRESS), 60),
        ("plain handle", handle_with_at(identity.handle), plain(46, _ADDRESS), 60),
        ("serif name", identity.name, serif(96, 38), room.height),
    )
    for name, text, style, tall in lines:
        if not text:
            continue
        laid = fit(text, style, Room(room.width, tall))
        top -= laid.height
        place = Place(MARGIN, top, room.width, laid.height)
        markup += signed_line(text, Look("div", name, laid.size), place)
        top -= _GAP
        fits = fits and laid.fits
    return _Signed(markup, top, fits)


def _face(slide: FamilySlide, identity: SlideIdentity, top: float) -> str:
    """The portrait in a window frame, or the mark of a company on a dark sign."""
    if not identity.avatar_src:
        return ""
    place = Place(MARGIN, top, _FACE, _FACE)
    if slide.is_logo:
        return logo(identity, place, "var(--night)")
    return portrait(identity, place)


def _knoll(top: float, right: float) -> str:
    """The near hill the signature stands on, as high as it needs."""
    return (
        f'<path class="night" d="M0 {top + 26:.0f}C{right * 0.3:.0f} {top - 34:.0f} '
        f"{right * 0.72:.0f} {top - 22:.0f} {right:.0f} {top + 96:.0f}"
        f"C{right + 120:.0f} {top + 190:.0f} {right + 260:.0f} {FOOT - 130} 1080 "
        f'{FOOT - 90}V1350H0Z"/>'
    )


@dataclass(frozen=True)
class _Corner:
    """The lower left: the hill, the face on it and the name under the face."""

    slide: FamilySlide
    house_width: float

    @property
    def identity(self) -> SlideIdentity:
        return self.slide.identity or NOBODY

    @property
    def room(self) -> Room:
        """What the house at the right leaves for the name."""
        beside = SLIDE_WIDTH - MARGIN - self.house_width - 34
        return Room(beside if self.house_width else WIDTH, 330)

    @property
    def signed(self) -> _Signed:
        lowest = min(FOOT, floor_of(self.slide))
        return _signature(self.slide, lowest - 22, self.room)

    @property
    def top(self) -> float:
        """Where the face begins, or the name where there is no face."""
        return self.signed.top - (_FACE + 8 if self.identity.avatar_src else 0)

    def drawn(self) -> str:
        return _face(self.slide, self.identity, self.top) + self.signed.markup


def _house(slide: FamilySlide, end: float, wide: float) -> str:
    """The open door under a sentence that ends at ``end``; nothing without room."""
    if not wide:
        return ""
    found = drawn(Building.DOORSTEP)
    stand = min(FOOT, floor_of(slide) - 6)
    scale = min((stand - end - 30) / found.height, wide / found.width)
    left = SLIDE_WIDTH - found.width * scale - 14
    return placed(Building.DOORSTEP, Stand(left, stand, scale, 1, "--paper"))


def _dawn(slide: FamilySlide, house_width: float) -> DrawnSlide:
    """The sentence in the sky, the signature at the left and the house at the right."""
    corner = _Corner(slide, house_width)
    top, right = corner.top, corner.room.width
    laid = fit(slide.heading, serif(128, 48), Room(WIDTH, top - 70 - _TOP))
    end = _TOP + laid.height
    busy = (Busy(0, right + 60), Busy(SLIDE_WIDTH - house_width - 30, SLIDE_WIDTH))
    hills = View(slide, end, "sun", busy).drawn() + _knoll(top - 46, right)
    markup = (
        drawing(hills + ground(slide) + _house(slide, end, house_width))
        + text_block(
            slide.heading,
            Look("h2", "serif title", laid.size),
            Place(MARGIN, _TOP, WIDTH, laid.height),
        )
        + corner.drawn()
        + label_slot(MARGIN, 40)
        + notice_strip(slide, plain(34), MARGIN)
    )
    credit = credit_place(560, 44, SLIDE_WIDTH - 560 - MARGIN)
    fits = laid.fits and corner.signed.fits and end + 50 <= top
    return DrawnSlide(markup, "amanhecer", {"--ink": "var(--on-sun)"} | credit, fits)


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The last slide, with a smaller house or none where the texts are long."""
    ways = [lambda own, wide=wide: _dawn(own, wide) for wide in (640, 560, 470, 0)]
    return first_that_fits(slide, ways)


__all__ = ["draw_closing"]
