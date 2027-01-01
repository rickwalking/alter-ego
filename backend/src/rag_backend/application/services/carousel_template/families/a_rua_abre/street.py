"""The street: walls, wire, pipes and pavement of one long picture.

Everything is a function of the place in the long picture, so that the right edge of a
slide and the left edge of the next one always meet, for any number of slides.
"""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    FamilySlide,
)

FOOT = 1200
"""Where the walls end and the pavement begins."""

_CORNICE, _WALL_TOP = 62, 92
_SEAMS = (24, -22, 18, -26, 28)
"""How far the border of two houses lies from the edge of the slides, in turn."""

_WIRE_TOP, _SAGS = 20, (44, 30, 50, 36)
_BRICK, _COURSE, _TILE, _SLANT, _PLANK = 160, 80, 140, 92, 108


@dataclass(frozen=True)
class House:
    """The colours of one house by name: its wall, the lines on it and its sign."""

    wall: str
    lines: str
    pattern: str
    cornice: str
    sign: str
    edge: str


_HOUSES = (
    House("sun", "deep", "brick", "deep", "paper", "line"),
    House("deep", "pale", "brick", "sun", "plate", "paper"),
    House("paper", "deep", "tile", "sun", "deep", "sun"),
    House("deep", "pale", "slant", "sun", "plate", "paper"),
    House("sun", "deep", "brick", "paper", "deep", "paper"),
    House("deep", "pale", "brick", "sun", "paper", "sun"),
)
_LAST = House("paper", "deep", "plank", "deep", "plate", "line")
_LAST_AFTER_PAPER = House("sun", "deep", "brick", "deep", "paper", "line")


def house_of(number: int, total: int) -> House:
    """The house of slide ``number``; the last one is unlike the one beside it."""
    usual = _HOUSES[(number - 1) % len(_HOUSES)]
    if number < total or total == 1:
        return usual
    beside = _HOUSES[(number - 2) % len(_HOUSES)]
    return _LAST_AFTER_PAPER if beside.wall == _LAST.wall else _LAST


def _seam(after: int, total: int) -> int:
    """The border after slide ``after``, from the edge; none at the two ends."""
    return _SEAMS[after % len(_SEAMS)] if 0 < after < total else 0


@dataclass(frozen=True)
class _Stretch:
    """A piece of wall from ``left`` to ``right`` in the long picture."""

    left: int
    right: int


def _steps(start: float, end: float, step: int) -> range:
    first = int(start // step) * step
    return range(first, int(end) + step, step)


def _brick(place: _Stretch) -> str:
    rows = range(_WALL_TOP, FOOT, _COURSE)
    path = "".join(f"M{place.left} {y}H{place.right}" for y in rows)
    for at, y in enumerate(rows):
        shift = _COURSE if at % 2 else 0
        path += "".join(
            f"M{x + shift} {y}v{_COURSE}"
            for x in _steps(place.left - _COURSE, place.right, _BRICK)
            if place.left < x + shift < place.right
        )
    return path


def _tile(place: _Stretch) -> str:
    half = _TILE // 2
    path = "".join(
        f"M{place.left} {y}H{place.right}" for y in range(_WALL_TOP, FOOT, half)
    )
    return path + "".join(
        f"M{x} {_WALL_TOP}V{FOOT}" for x in _steps(place.left, place.right, half)
    )


def _slant(place: _Stretch) -> str:
    tall = FOOT - _WALL_TOP
    return "".join(
        f"M{x} {_WALL_TOP}l{-tall} {tall}"
        for x in _steps(place.left, place.right + tall, _SLANT)
    )


def _plank(place: _Stretch) -> str:
    return "".join(
        f"M{x} {_WALL_TOP}V{FOOT}M{x + 12} {_WALL_TOP}V{FOOT}"
        for x in _steps(place.left, place.right, _PLANK)
    )


_PATTERNS = {"brick": _brick, "tile": _tile, "slant": _slant, "plank": _plank}


def _wall(house: House, place: _Stretch, start: int) -> str:
    """One house from ``place``, as the slide that begins at ``start`` sees it."""
    left, wide = place.left - start, place.right - place.left
    tall = FOOT - _CORNICE
    drawn = _PATTERNS[house.pattern](place)
    return (
        f'<svg x="{left}" y="{_CORNICE}" width="{wide}" height="{tall}" '
        f'viewBox="{place.left} {_CORNICE} {wide} {tall}">'
        f'<path class="{house.wall}" d="M{place.left} {_CORNICE}h{wide}v{tall}'
        f'h-{wide}Z"/><path class="on-{house.wall} seams" d="{drawn}"/>'
        f'<path class="{house.cornice}" d="M{place.left} {_CORNICE}h{wide}'
        f'v{_WALL_TOP - _CORNICE}h-{wide}Z"/></svg>'
    )


def _walls(slide: FamilySlide) -> str:
    """The house of the slide, and what is seen of the two beside it."""
    number, total = slide.number, max(slide.total, slide.number)
    start = (number - 1) * SLIDE_WIDTH
    before, after = _seam(number - 1, total), _seam(number, total)
    borders = [
        (number - 1, start, start + before),
        (number, start + max(0, before), start + SLIDE_WIDTH + min(0, after)),
        (number + 1, start + SLIDE_WIDTH + after, start + SLIDE_WIDTH),
    ]
    return "".join(
        _wall(house_of(at, total), _Stretch(left, right), start)
        for at, left, right in borders
        if right > left
    )


def _wire(slide: FamilySlide) -> str:
    """The wire between the posts, which stand on the borders of the houses."""
    path = ""
    for at in (slide.number - 1, slide.number, slide.number + 1):
        ends = [
            (each - slide.number + 1) * SLIDE_WIDTH + _seam(each, slide.total)
            for each in (at - 1, at)
        ]
        low = _WIRE_TOP + _SAGS[at % len(_SAGS)] * 4 / 3
        third = (ends[1] - ends[0]) / 3
        path += (
            f"M{ends[0]} {_WIRE_TOP}C{ends[0] + third:.0f} {low:.0f} "
            f"{ends[1] - third:.0f} {low:.0f} {ends[1]} {_WIRE_TOP}"
        )
    return f'<path class="wire" d="{path}"/>'


def _post(x: float) -> str:
    """What holds the wire at the border of two houses."""
    return (
        f'<path class="night post" d="M{x - 13} 0H{x + 13}V{FOOT + 14}H{x - 13}Z"/>'
        f'<path class="wire" d="M{x - 24} {_WIRE_TOP}H{x + 24}"/>'
    )


def _pipe(x: float) -> str:
    """A rain pipe with its clamps."""
    clamps = "".join(f"M{x - 21} {y}H{x + 21}" for y in range(260, FOOT, 310))
    return (
        f'<path class="pale post" d="M{x - 13} {_CORNICE}H{x + 13}'
        f'V{FOOT + 8}H{x - 13}Z"/><path class="clamp" d="{clamps}"/>'
    )


def _pot(x: float) -> str:
    """A plant in a pot, half on this slide and half on the next one."""
    return (
        f'<g class="ware" transform="translate({x:.0f} {FOOT + 16})">'
        '<path class="p o" d="M-6 -78C-50 -110 -56 -170 -34 -204C-6 -176 4 -130 0 -78'
        'ZM4 -78C-6 -140 10 -200 34 -232C56 -190 50 -120 14 -78Z"/>'
        '<path class="s o" d="M-44 -84L46 -88L34 0L-32 2Z"/></g>'
    )


def _borders(slide: FamilySlide) -> str:
    """The posts, pipes and plants at the two edges of the slide."""
    drawn = ""
    for after, edge in ((slide.number - 1, 0), (slide.number, SLIDE_WIDTH)):
        if not 0 < after < slide.total:
            continue
        x = edge + _seam(after, slide.total)
        drawn += (_post if after % 2 else _pipe)(x)
        drawn += _pot(edge) if after % 3 == 1 else ""
    return drawn


def pavement(slide: FamilySlide) -> str:
    """The ground of the street, with a joint that runs over the edge of the slides."""
    end = SLIDE_HEIGHT
    joints = "".join(
        f"M{x} {FOOT + 20}L{x + 44} {end}" for x in (-22, SLIDE_WIDTH - 22)
    )
    shown = joints if slide.total > 1 else ""
    return (
        f'<path class="pale" d="M0 {FOOT}H{SLIDE_WIDTH}V{end}H0Z"/>'
        f'<path class="line" d="M0 {FOOT}h{SLIDE_WIDTH}v20h-{SLIDE_WIDTH}Z"/>'
        f'<path class="joint" d="{shown}"/>'
    )


def street(slide: FamilySlide) -> str:
    """All that lies behind the shop of the slide."""
    sky = f'<path class="night" d="M0 0H{SLIDE_WIDTH}V{_CORNICE + 2}H0Z"/>'
    return sky + _walls(slide) + pavement(slide) + _wire(slide) + _borders(slide)


__all__ = ["FOOT", "House", "house_of", "pavement", "street"]
