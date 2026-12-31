"""The slides with a title and a text: four shops, one after the other."""

from __future__ import annotations

from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    Draw,
    DrawnSlide,
    FamilySlide,
    Room,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Stand,
    placed,
)

from .front import OPENING_GAP, Box, inked, inner, opening, panel, rolled, sign_over
from .lettering import body_line, plain
from .scene import Parts, on_pavement, shop, small_things, ware_on
from .street import FOOT, house_of
from .wares import Spot, stand

_TITLE = Room(300, 0)
_LARGEST = 54
_DIVIDER = 520
_LEAST_WARE = 190
_SHELF_ROOM, _LEAST_SHELF = 250, 200
_PHOTO_NAMES = ("foto-na-vitrine", "foto-e-quadro", "foto-aberta")
_EASY = 42
"""A text is this large before anything stands under it."""


def _shelf(y: float) -> str:
    return panel(Box(78, y, _DIVIDER, y + 20), "line")


def _on_shelves(slide: FamilySlide, top: float) -> str:
    """Two small things on one shelf, and the thing of the shop under it."""
    drawn = f'<path class="rule" d="M{_DIVIDER} {top + 10:.0f}V{FOOT}"/>'
    left, wide = 88, _DIVIDER - 98
    middle = left + wide / 2
    ware = ware_on(slide)
    room = FOOT - top - 40
    tall = room - _SHELF_ROOM if room > 2 * _SHELF_ROOM else min(room, 420)
    spot = Spot(middle, FOOT - 6, wide, tall)
    drawn += stand(ware, spot)
    above = FOOT - 6 - spot.size(ware)[1] - 50
    if above - top < _LEAST_SHELF:
        return drawn
    foot = min(above, top + 290)
    drawn += _shelf(foot)
    for at, sill in enumerate(small_things(slide.subjects[slide.number - 1 :][:1], 2)):
        drawn += placed(sill, Stand(left + 8 + at * 208, foot + 2, 1, 1))
    return drawn


def _middle(room: float, height: float) -> float:
    """How far down a text of ``height`` begins to be in the middle of ``room``."""
    return max(0.0, (room - height) / 2)


def _shelves(slide: FamilySlide) -> DrawnSlide:
    """Things at the left, the text at the right of the window."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + OPENING_GAP
    shutter, begin = rolled(slide, top)
    room = Room(424, FOOT - begin - 90)
    words = body_line(slide.body, plain(46), room)
    under = begin + 44 + max(0.0, (room.height - words.height) * 0.3)
    parts = Parts(
        top,
        sign.shapes()
        + opening(slide, top, "pale")
        + _on_shelves(slide, begin)
        + shutter,
        "",
        sign.texts() + inked(words.at(_DIVIDER + 38, under, room.width), "pale"),
        sign.fits and words.laid.fits,
    )
    return shop(slide, "prateleiras", parts)


def _glass(top: float) -> str:
    """A large mirror with light on its corners."""
    left, right, end = 112, 968, FOOT - 14
    high = top + 44
    return (
        f'<path class="pale edge-line" d="M{left} {end}V{high + 116:.0f}'
        f"Q{left} {high:.0f} {left + 120} {high:.0f}L{right - 120} {high - 6:.0f}"
        f'Q{right} {high:.0f} {right} {high + 116:.0f}V{end - 4}Z"/>'
        f'<path class="gleam" d="M{left + 38} {high + 130:.0f}q2 -84 86 -92h120'
        f"M{right - 38} {high + 126:.0f}q-2 -84 -86 -92h-120"
        f'M{left + 38} {high + 190:.0f}v120M{right - 38} {high + 186:.0f}v90"/>'
    )


def _mirror(slide: FamilySlide) -> DrawnSlide:
    """The text on a mirror, and the thing of the shop before it."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + OPENING_GAP
    begin = top + 44 + 72
    thing, _, high = on_pavement(slide, min(370, FOOT + 84 - begin - 190))
    room = Room(720, high - 24 - begin)
    words = body_line(slide.body, plain(_LARGEST), room).centred()
    under = begin + _middle(room.height, words.height)
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "night") + _glass(top),
        thing,
        sign.texts() + inked(words.at(180, under, room.width), "pale"),
        sign.fits and words.laid.fits and FOOT + 84 - high >= _LEAST_WARE,
    )
    return shop(slide, "espelho", parts)


def _hung(slide: FamilySlide, box: Box, over: float) -> str:
    """A board on two pegs under a sign that ends at ``over``."""
    pegs = "".join(f"M{x} {over + 4:.0f}V{box.top + 8:.0f}" for x in (170, 910))
    return (
        f'<path class="rule" d="{pegs}"/>'
        + panel(box, "paper edge-line", slide.number)
        + f'<path class="rule loud" d="M120 {box.bottom - 52:.0f}H960"/>'
    )


def _skirting(slide: FamilySlide, high: float) -> str:
    """A pale foot of a dark wall, or the thing before it would not be seen."""
    is_dark = house_of(slide.number, slide.total).wall == "deep"
    foot = Box(34, high - 20, 1046, FOOT)
    return panel(foot, "pale edge-line thin", 3) if is_dark else ""


def _board(slide: FamilySlide) -> DrawnSlide:
    """The text on a board on the wall, and the thing of the shop on the pavement."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + 56
    thing, _, high = on_pavement(slide, min(400, FOOT + 84 - top - 220))
    room = Room(840, high - top - 86)
    words = body_line(slide.body, plain(_LARGEST + 4), room).centred()
    box = Box(62, top, 1018, max(high + 46, top + 260))
    under = top + 44 + _middle(room.height, words.height)
    parts = Parts(
        top,
        _skirting(slide, high) + sign.shapes() + _hung(slide, box, sign.end),
        thing,
        sign.texts() + words.at(120, under, room.width),
        sign.fits and words.laid.fits and FOOT + 84 - high >= _LEAST_WARE,
    )
    return shop(slide, "quadro", parts)


def _lamp(x: float, top: float, drop: float) -> str:
    """A lamp that hangs from the ceiling and is on."""
    y = top + drop
    return (
        f'<g class="ware"><path class="b" d="M{x} {top:.0f}V{y:.0f}"/>'
        f'<path class="c o" d="M{x - 86} {y + 122:.0f}Q{x} {y + 172:.0f} {x + 86} '
        f'{y + 118:.0f}Z"/><path class="s o" d="M{x - 156} {y + 124:.0f}Q{x - 142} '
        f"{y + 8:.0f} {x} {y - 4:.0f}Q{x + 142} {y + 8:.0f} {x + 156} "
        f'{y + 118:.0f}Z"/></g>'
    )


def _lamps(slide: FamilySlide, tall: float) -> DrawnSlide:
    """Two lamps over the text, and the thing of the shop under it in ``tall``."""
    sign = sign_over(slide, _TITLE)
    top = sign.end + OPENING_GAP
    ceiling = inner(top).top
    begin = ceiling + 250
    ware, spot = ware_on(slide), Spot(540, FOOT - 4, 620, tall)
    room = Room(820, spot.foot - spot.size(ware)[1] - 30 - begin)
    words = body_line(slide.body, plain(48), room).centred()
    under = begin + _middle(room.height, words.height)
    lamps = _lamp(300, ceiling, 56) + _lamp(780, ceiling, 34)
    thing = stand(ware, spot) if tall else ""
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "paper") + lamps + thing,
        "",
        sign.texts() + words.at(130, under, room.width),
        sign.fits and words.laid.fits and (not tall or words.look.size >= _EASY),
    )
    return shop(slide, "lampadas", parts)


def _written_window(slide: FamilySlide) -> DrawnSlide:
    """A long text over the whole window."""
    sign = sign_over(slide, Room(230, 0))
    top = sign.end + 34
    begin = inner(top).top + 30
    room = Room(844, FOOT - begin - 30)
    words = body_line(slide.body, plain(48), room)
    free = room.height - words.height
    spot = Spot(540, FOOT - 4, 620, min(320.0, free - 20))
    thing = stand(ware_on(slide), spot) if free > _LEAST_WARE else ""
    under = begin if thing else begin + _middle(room.height, words.height)
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "paper") + thing,
        "",
        sign.texts() + words.at(118, under, room.width),
        sign.fits and words.laid.fits,
    )
    return shop(slide, "vitrine-escrita", parts)


def _with_photo(slide: FamilySlide) -> DrawnSlide:
    """The photo in the window, and the text on a board at its foot."""
    sign = sign_over(slide, Room(250, 0))
    top = sign.end + OPENING_GAP
    words = body_line(slide.body, plain(46), Room(836, inner(top).height - 70))
    words = words.centred() if slide.turn % 2 else words
    begin = FOOT - 84 - words.height
    board = panel(Box(62, begin, 1018, FOOT - 18), "paper edge-line", slide.number)
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, "night"),
        board if slide.body else "",
        sign.texts() + words.at(122, begin + 28, 836),
        sign.fits and words.laid.fits,
        begin,
    )
    return shop(slide, _PHOTO_NAMES[slide.turn % len(_PHOTO_NAMES)], parts)


def _lit(slide: FamilySlide) -> DrawnSlide:
    """The lamps, with the thing of the shop where the text leaves room for it."""
    ways = [partial(_lamps, tall=tall) for tall in (300, 210, 0)]
    return first_that_fits(slide, ways)


_TURNS: tuple[Draw, ...] = (_shelves, _mirror, _board, _lit)


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A title and a text in the next shop of the street, or all over its window."""
    if slide.picture:
        return first_that_fits(slide, (_with_photo, _written_window))
    first = _TURNS[slide.turn % len(_TURNS)]
    others = [each for each in (_mirror, _board) if each is not first]
    return first_that_fits(slide, (first, *others, _written_window))


__all__ = ["draw_text"]
