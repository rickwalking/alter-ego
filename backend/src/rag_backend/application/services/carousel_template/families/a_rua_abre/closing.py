"""The last slide: the street is open, and the last door is that of who signs."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    SetText,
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
    Stand,
    placed,
)
from rag_backend.application.services.carousel_template.identity import handle_with_at

from .front import SIGN_TOP, Box, door_plate, inked, panel, slats
from .lettering import MARGIN, OPEN, headline, painted, plain, plate_word
from .scene import small_things, ware_on
from .street import FOOT, house_of, street
from .wares import Spot, stand

_FACE = 150
_ADDRESS = 24
"""A very long address may be smaller than a text to read."""

_BESIDE = 420
"""Where the shop of who signs begins when the first shop stands beside it."""


@dataclass(frozen=True)
class _Signed:
    """One line of who signs, at its size."""

    name: str
    text: str
    laid: SetText


@dataclass(frozen=True)
class _Shop:
    """The shop of who signs, from ``left`` to the end of the slide."""

    slide: FamilySlide
    left: float
    foot: float
    """Where its texts end: over the pavement, and over a notice on it."""

    @property
    def wide(self) -> float:
        return 1026 - self.left

    @property
    def text_wide(self) -> float:
        return self.wide - 176

    @property
    def text_left(self) -> float:
        return self.left + 58

    @property
    def name(self) -> SetText:
        identity = self.slide.identity or NOBODY
        style, room = painted(118, 40), Room(self.wide - 90, 280)
        return headline(identity.name, style, room)

    @property
    def sign(self) -> Box:
        tall = self.name.height + 62 if self.name.lines else 0
        return Box(self.left, SIGN_TOP, 1026, SIGN_TOP + tall)

    @property
    def door(self) -> Box:
        """The open doorway."""
        top = self.sign.bottom + (34 if self.name.lines else 10)
        return Box(self.left, top, 1030, FOOT + 8)


def _lines(shop: _Shop, width: float) -> list[_Signed]:
    """The account and the site in ``width``, without those that are missing."""
    identity = shop.slide.identity or NOBODY
    offered = [
        ("handle", handle_with_at(identity.handle), painted(62, _ADDRESS)),
        ("plain site", identity.website or "", plain(38, _ADDRESS)),
    ]
    return [
        _Signed(name, text, fit(text, style, Room(width, 72)))
        for name, text, style in offered
        if text
    ]


def _face(shop: _Shop, top: float) -> str:
    """The logo of a company or the portrait of a person."""
    identity = shop.slide.identity or NOBODY
    place = Place(shop.text_left, top, _FACE, _FACE)
    if shop.slide.is_logo:
        return logo(identity, place, "var(--night)")
    return portrait(identity, place)


def _signature(shop: _Shop) -> tuple[str, float, bool]:
    """The face or logo, the account and the site at the foot of the doorway."""
    has_face = bool((shop.slide.identity or NOBODY).avatar_src)
    aside = _FACE + 26 if has_face else 0
    lines = _lines(shop, shop.text_wide - aside)
    tall = sum(each.laid.height for each in lines)
    top = shop.foot - 34 - max(tall, _FACE if has_face else 0)
    y, markup = (shop.foot - 34 + top - tall) / 2, ""
    for each in lines:
        place = Place(
            shop.text_left + aside, y, shop.text_wide - aside, each.laid.height
        )
        look = Look("div", each.name, each.laid.size)
        markup += signed_line(each.text, look, place)
        y += each.laid.height
    markup += _face(shop, top) if has_face else ""
    beside = ' class="beside"' if has_face else ""
    return f"<div{beside}>{markup}</div>", top, all(each.laid.fits for each in lines)


def _lamp(x: float, top: float) -> str:
    return (
        f'<g class="ware"><path class="l" d="M{x:.0f} {top:.0f}v34"/>'
        f'<path class="s o" d="M{x - 46:.0f} {top + 34:.0f}h92l24 50h-140Z"/></g>'
    )


def _leaf(shop: _Shop) -> str:
    """The door of the shop, which stands open."""
    top, right, foot = shop.door.top, shop.door.right, FOOT
    leaf = (
        f"M{right - 66:.0f} {top + 34:.0f}L{right + 12:.0f} {top + 70:.0f}"
        f"V{foot - 2:.0f}L{right - 74:.0f} {foot - 24:.0f}Z"
    )
    pane = (
        f"M{right - 46:.0f} {top + 98:.0f}L{right - 8:.0f} {top + 118:.0f}"
        f"V{top + 470:.0f}L{right - 48:.0f} {top + 452:.0f}Z"
    )
    return (
        f'<path class="pale edge-line" d="{leaf}"/>'
        f'<path class="paper edge-line thin" d="{pane}"/>'
        f'<circle class="line" cx="{right - 54:.0f}" cy="{top + 520:.0f}" r="12"/>'
    )


def _front(shop: _Shop) -> str:
    """Its sign, its doorway with the light on, and its open door."""
    door, house = shop.door, house_of(shop.slide.number, shop.slide.total)
    glass = Box(door.left + 24, door.top + 24, door.right - 20, FOOT)
    edge = "edge-line" if house.wall != "deep" else "edge-paper"
    return (
        (panel(shop.sign, f"{house.sign} {edge}", 1) if shop.name.lines else "")
        + panel(door, "night edge-line", 2)
        + panel(glass, "paper", 2)
        + panel(Box(glass.left, glass.top, glass.right, glass.top + 64), "sun", 2)
        + _lamp(shop.text_left + shop.text_wide / 2, glass.top)
        + _leaf(shop)
    )


def _shelves(slide: FamilySlide) -> str:
    """Two small things on the shelves of the first shop, over its large one."""
    offered = small_things(slide.subjects[:-1], 2)
    drawn = ""
    for sill, y in zip(offered, (690, 940), strict=True):
        drawn += placed(sill, Stand(113, y, 1, 1))
        drawn += panel(Box(66, y - 4, 350, y + 14), "line")
    return drawn


def _first_shop(slide: FamilySlide) -> tuple[str, str]:
    """The shop of the first slide, open now, with its thing before it."""
    front = Box(44, 330, 372, FOOT + 8)
    glass = Box(66, 350, 350, FOOT)
    shutter = Box(66, 350, 350, 430)
    ware = ware_on(slide)
    spot = Spot(206, min(FOOT + 46, floor_of(slide) - 8), 372, 286)
    shapes = (
        panel(front, "night edge-line", 1)
        + panel(glass, "sun", 1)
        + panel(shutter, "pale")
        + slats(shutter, 20)
        + panel(Box(60, 424, 356, 442), "line")
        + _shelves(slide)
        + stand(ware, spot)
    )
    word = plate_word(OPEN, slide.language)
    return shapes, door_plate(word, Place(62, 172, 292))


def _name(shop: _Shop) -> str:
    """The name of who signs, on the sign of the last shop."""
    slide, laid = shop.slide, shop.name
    text = (slide.identity or NOBODY).name
    if not text:
        return ""
    place = Place(shop.left + 45, SIGN_TOP + 31, shop.wide - 90, laid.height)
    words = signed_line(text, Look("div", "sign name", laid.size), place)
    return inked(words, house_of(slide.number, slide.total).sign)


def _invitation(shop: _Shop, high: float) -> tuple[str, bool]:
    """The last sentence, in the doorway over a line at ``high``."""
    top, text = shop.door.top + 126, shop.slide.heading
    room = Room(shop.text_wide, high - 50 - top)
    laid = headline(text, painted(104, 46), room)
    under = top + max(0.0, (room.height - laid.height) / 2)
    place = Place(shop.text_left, under, room.width, laid.height)
    return text_block(text, Look("h2", "sign title", laid.size), place), laid.fits


def _rule(shop: _Shop, y: float) -> str:
    """The line between the sentence and who signs."""
    return f'<path class="rule loud" d="M{shop.text_left} {y:.0f}h{shop.text_wide}"/>'


def _open(slide: FamilySlide, left: float) -> DrawnSlide:
    """The doorway at ``left``, with the first shop beside it where there is room."""
    floor = floor_of(slide)
    shop = _Shop(slide, left, min(FOOT, floor - 10))
    signed, high, is_signed = _signature(shop)
    words, is_said = _invitation(shop, high)
    shapes, plate = _first_shop(slide) if left > MARGIN else ("", "")
    markup = (
        drawing(street(slide) + _front(shop) + _rule(shop, high - 26) + shapes)
        + _name(shop)
        + words
        + signed
        + plate
        + label_slot(MARGIN, 12)
        + f'<div class="notice-ground">{notice_strip(slide, plain(34), MARGIN)}</div>'
    )
    credit = credit_place(560, min(FOOT + 26, floor - 44), SLIDE_WIDTH - 560 - MARGIN)
    fits = is_said and is_signed and shop.name.fits
    return DrawnSlide(markup, "rua-aberta", credit, fits)


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The last slide; long texts take the place of the first shop."""
    ways = [partial(_open, left=left) for left in (_BESIDE, 54)]
    return first_that_fits(slide, ways)


__all__ = ["draw_closing"]
