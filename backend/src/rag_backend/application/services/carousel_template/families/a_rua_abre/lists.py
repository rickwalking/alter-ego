"""The lists: a door for every point, or boards that hang before the shop."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
from itertools import product

from rag_backend.application.services.carousel_template.families.kit import (
    Draw,
    DrawnSlide,
    FamilySlide,
    ItemSizes,
    Place,
    Room,
    first_that_fits,
    fit,
    listed,
)

from .front import OPENING_GAP, Box, awning, inner, opening, panel, sign_over
from .lettering import SMALLEST, painted, plain
from .scene import Parts, shop, ware_on
from .street import FOOT
from .wares import Spot, stand

_SIZES = (
    (54, 42),
    (50, 40),
    (46, 40),
    (42, 38),
    (40, 36),
    (38, 36),
    (36, 34),
    (34, 34),
)
_DOOR_SIZES = tuple(
    (title, body)
    for body, title in product((42, 40, 38, 36, 34), (56, 50, 46, 42, 38, 34))
)
_ENDLESS = 9_999
_LEAST_THING = 150
_DOORS = ("paper", "pale", "plate", "paper")
_HEAD_PAD = 34
_CLOTH, _IN_TWO_ROWS = 104, 4
_OVER_KNOB = 136
"""What a door needs under its head and its text, so that no word is at the knob."""
_BOARD_PAD, _LEAST_PAD, _ROW_PAD = 64, 50, 22
"""What a board has over and under its texts with the gap below it, and what a row of
one board for all points has."""

_LEAST_ROW_PAD = 12
"""The same where the texts are so long that each point has a row of its own height."""

_APART = 14


@dataclass(frozen=True)
class _Laid:
    """The points at one size: the tallest title, the tallest text, the tallest item."""

    sizes: ItemSizes
    title: float
    body: float
    item: float


def _laid(slide: FamilySlide, width: float, sizes: tuple[int, int]) -> _Laid | None:
    """The points at ``sizes`` in a column of ``width``; None where a word is wider."""
    room = Room(width, _ENDLESS)
    pairs = [
        (
            fit(point.title, painted(sizes[0], sizes[0]), room),
            fit(point.body, plain(sizes[1], sizes[1]), room),
        )
        for point in slide.points
    ]
    if any(not (title.fits and body.fits) for title, body in pairs):
        return None
    return _Laid(
        ItemSizes(*sizes),
        max((title.height for title, _ in pairs), default=0),
        max((body.height for _, body in pairs), default=0),
        max((title.height + body.height for title, body in pairs), default=0),
    )


@dataclass(frozen=True)
class _Grid:
    """Doors in rows between ``top`` and the pavement."""

    top: float
    columns: int
    rows: int

    @property
    def wide(self) -> float:
        return 960 / self.columns

    @property
    def tall(self) -> float:
        return (FOOT - self.top) / self.rows

    def box(self, at: int) -> Box:
        """The door of point ``at``."""
        left = 60 + self.wide * (at % self.columns)
        top = self.top + self.tall * (at // self.columns)
        last = at // self.columns == self.rows - 1
        end = top + self.tall + (6 if last else -22)
        return Box(left + 11, top, left + self.wide - 11, end)


def _door(box: Box, head: float, at: int) -> str:
    """One door or window: its board at the top and its leaf."""
    colors = f"{_DOORS[at % len(_DOORS)]} edge-line"
    board = Box(box.left + 16, box.top + 16, box.right - 16, box.top + 16 + head)
    return panel(box, colors, at) + panel(board, "deep", at + 1)


def _knob(box: Box) -> str:
    return (
        f'<circle class="line" cx="{box.right - 40:.0f}" '
        f'cy="{box.bottom - 60:.0f}" r="15"/>'
    )


def _doors_of(slide: FamilySlide, grid: _Grid, laid: _Laid) -> tuple[str, str]:
    """The doors and what is written on them."""
    head = laid.title + _HEAD_PAD
    boxes = [grid.box(at) for at in range(len(slide.points))]
    shapes = "".join(_door(box, head, at) for at, box in enumerate(boxes))
    shapes += "".join(map(_knob, boxes)) if grid.rows == 1 else ""
    items = "".join(
        f'<div class="feature-item" style="width:{grid.wide:.0f}px;'
        f"height:{grid.tall:.0f}px;padding:16px 36px 0;"
        f'--ink:var(--on_{_DOORS[at % len(_DOORS)]})">'
        f"{listed(point, laid.sizes, {})}</div>"
        for at, point in enumerate(slide.points)
    )
    place = Place(60, grid.top, 960)
    room = grid.tall * grid.rows
    style = f"{place.css()};--head:{head:.0f}px;--under:22px"
    return shapes, (
        f'<div class="points doors" data-block data-room="{room:.0f}" '
        f'style="{style}">{items}</div>'
    )


def _door_grid(slide: FamilySlide, end: float) -> _Grid:
    """The doors under a sign that ends at ``end``; four of them are in two rows."""
    count = max(1, len(slide.points))
    if count == _IN_TWO_ROWS:
        return _Grid(end + 48, 2, 2)
    return _Grid(end + 24 + _CLOTH, count, 1)


def _laid_in(slide: FamilySlide, grid: _Grid) -> _Laid | None:
    """The points at the largest sizes that every door has room for."""
    spare = _HEAD_PAD + (_OVER_KNOB if grid.rows == 1 else 60)
    laid = (_laid(slide, grid.wide - 72, sizes) for sizes in _DOOR_SIZES)
    fitting = (
        each for each in laid if each and each.title + each.body + spare <= grid.tall
    )
    return next(fitting, None)


def _doors(slide: FamilySlide, title: float) -> DrawnSlide:
    """A door for each point under one awning, or four windows."""
    sign = sign_over(slide, Room(title, 150), reading=42)
    grid = _door_grid(slide, sign.end)
    found = _laid_in(slide, grid)
    laid = found or _Laid(ItemSizes(SMALLEST, SMALLEST), 40, 40, 80)
    shapes, texts = _doors_of(slide, grid, laid)
    is_row = grid.rows == 1
    cloth = awning(sign.end + 6, _CLOTH) if is_row else ""
    fits = sign.fits and found is not None and len(slide.points) > 1
    parts = Parts(
        grid.top, sign.shapes() + shapes + cloth, "", sign.texts() + texts, fits
    )
    return shop(slide, "portas" if is_row else "janelas", parts)


@dataclass(frozen=True)
class _Tried:
    """One way to share the slide between the sign, what is behind, and the boards.

    ``title`` is what the heading may be high, ``behind`` what stays free over the
    boards. A way that ``is_one`` has one board for all points and small texts. One that
    ``is_close`` gives each point the room it needs, not the same to all.
    """

    title: float
    behind: float = 0
    is_one: bool = False
    is_numbered: bool = False
    is_close: bool = False

    @property
    def reading(self) -> int:
        """The largest size of the text on the sign."""
        return SMALLEST if self.is_one else 42

    @property
    def gap(self) -> float:
        """What is between the sign and the first board."""
        return 34 if self.is_one else OPENING_GAP + 30

    @property
    def least(self) -> float:
        return _ROW_PAD if self.is_one else _LEAST_PAD


@dataclass(frozen=True)
class _Boards:
    """The boards one under the other, from ``top``, each ``row`` tall."""

    slide: FamilySlide
    top: float
    row: float
    laid: _Laid
    way: _Tried
    own: tuple[float, ...] = ()

    def tall_of(self, at: int) -> float:
        """What point ``at`` takes."""
        return self.own[at] if self.own else self.row

    def start_of(self, at: int) -> float:
        """Where point ``at`` starts."""
        return self.top + (sum(self.own[:at]) if self.own else at * self.row)

    @property
    def tall(self) -> float:
        return sum(self.own) or self.row * len(self.slide.points)

    def _one(self) -> str:
        """One board with a line between two points."""
        rules = "".join(
            f"M118 {self.start_of(at):.0f}H962"
            for at in range(1, len(self.slide.points))
        )
        whole = Box(84, self.top - 8, 996, self.top + self.tall + 8)
        return (
            panel(whole, "paper edge-line thin", self.slide.number)
            + f'<path class="rule fine" d="{rules}"/>'
        )

    def _board(self, at: int) -> str:
        top = self.top + at * self.row
        box = Box(84, top, 996, top + self.row - _APART)
        return panel(box, "paper edge-line thin", at + self.slide.number)

    def shapes(self) -> str:
        if self.way.is_one:
            return self._one()
        return "".join(map(self._board, range(len(self.slide.points))))

    def texts(self) -> str:
        """The points, with their numbers where they are steps."""
        apart = 0 if self.way.is_one else _APART
        numbered = self.way.is_numbered
        items = "".join(
            '<div class="feature-item" '
            f'style="height:{self.tall_of(at - 1) - apart:.0f}px;'
            f'margin-bottom:{apart}px;width:912px;padding:0 34px">'
            + (f'<div class="badge">{at}</div>' if numbered else "")
            + f"<div>{listed(point, self.laid.sizes, {})}</div></div>"
            for at, point in enumerate(self.slide.points, start=1)
        )
        return (
            f'<div class="points boards" data-block data-room="{self.tall:.0f}" '
            f'style="{Place(84, self.top, 912).css()}">{items}</div>'
        )


def _boards_in(slide: FamilySlide, top: float, way: _Tried) -> _Boards | None:
    """The largest boards that fit between ``top`` and the pavement."""
    count = max(1, len(slide.points))
    pitch = (FOOT - 14 - top) / count
    for sizes in _SIZES:
        laid = _laid(slide, 844 - (98 if way.is_numbered else 0), sizes)
        if laid and laid.item + way.least <= pitch:
            row = min(pitch, laid.item + _BOARD_PAD)
            return _Boards(slide, FOOT - 14 - row * count, row, laid, way)
    return None


def _close_boards(slide: FamilySlide, top: float, way: _Tried) -> _Boards | None:
    """One board on which each point takes what its own texts need."""
    found = [
        _laid(replace(slide, points=(each,)), 844, _SIZES[-1]) for each in slide.points
    ]
    laid = [each for each in found if each is not None]
    free = FOOT - 14 - top - sum(each.item for each in laid)
    pad = min(_ROW_PAD, free / max(1, len(laid)))
    if len(laid) < len(found) or not laid or pad < _LEAST_ROW_PAD:
        return None
    own = tuple(each.item + pad for each in laid)
    return _Boards(slide, FOOT - 14 - sum(own), max(own), laid[0], way, own)


def _behind(slide: FamilySlide, top: float, end: float) -> str:
    """The open shop, and its thing where it is seen between ``top`` and the boards."""
    free = end - inner(top).top
    if slide.picture:
        return opening(slide, top, "night")
    if free <= _LEAST_THING:
        return opening(slide, top, "pale")
    spot = Spot(540, end + 22, 640, free - 6)
    return opening(slide, top, "plate") + stand(ware_on(slide), spot)


def _boards(slide: FamilySlide, way: _Tried) -> DrawnSlide:
    """Boards before the open shop, whose thing is seen over them."""
    sign = sign_over(slide, Room(way.title, 460), reading=way.reading)
    first = sign.end + way.gap
    lay = _close_boards if way.is_close else _boards_in
    found = lay(slide, first + way.behind, way)
    none = _Laid(ItemSizes(SMALLEST, SMALLEST), 0, 0, 0)
    boards = found or _Boards(slide, first, 60, none, way)
    top = min(sign.end + OPENING_GAP, boards.top - 34)
    parts = Parts(
        top,
        sign.shapes() + _behind(slide, top, boards.top),
        boards.shapes(),
        sign.texts() + boards.texts(),
        sign.fits and found is not None,
        boards.top,
    )
    name = "tabuas" if slide.turn % 2 == 0 else "tabuas-em-ordem"
    return shop(slide, name, parts)


def _board_ways(slide: FamilySlide) -> list[_Tried]:
    """From a large sign with much behind the boards to texts and nothing else."""
    is_numbered = slide.turn % 2 == 1
    ways = [
        _Tried(title, behind, is_numbered=is_numbered)
        for title, behind in ((230, 190), (170, 150), (230, 0), (120, 0))
    ]
    if slide.picture:
        ways[2:2] = [
            _Tried(title, 150, is_one=True, is_numbered=is_seen)
            for title, is_seen in ((230, is_numbered), (120, is_numbered), (120, False))
        ]
    tight = _Tried(120, is_one=True, is_numbered=is_numbered)
    bare = replace(tight, is_numbered=False)
    return [*ways, tight, bare, replace(bare, is_close=True)]


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """The list: doors on the first one, boards on the next one, and so on."""
    ways: list[Draw] = [partial(_boards, way=way) for way in _board_ways(slide)]
    if slide.turn % 2 == 0 and not slide.picture:
        ways[:0] = [partial(_doors, title=title) for title in (250, 170)]
    return first_that_fits(slide, ways)


__all__ = ["draw_points"]
