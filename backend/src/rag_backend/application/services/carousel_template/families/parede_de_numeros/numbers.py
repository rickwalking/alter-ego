"""The slide of numbers: a table whose figures are as large as what they say."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Look,
    Place,
    credit_place,
    line,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    Point,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
    low_credit,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .chart import Chart, columns
from .lettering import (
    MARGIN,
    SMALLEST_DISPLAY,
    TOP,
    display,
    note,
    plain,
    tag,
    title,
    words,
)

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_VALUE, _LABEL = 590, 350
_ROW_PAD, _LEAST_ROW = 26, 118
_TAIL = 0.1
"""What a figure needs under it, in its size: a "$" goes under its line."""

_LARGEST, _THOUSAND = 330, 3
_CHART, _FOOT = 250, 76
_LEAST_SHARE = 0.42
"""How small the figure of the least number is, against that of the greatest."""

_NUMBER = re.compile(r"\d[\d.,]*")


def _amount(value: str) -> tuple[float, str] | None:
    """The number in ``value`` and what is around it; None without exactly one.

    A mark before the last three digits parts thousands, any other one decimals.
    """
    found = _NUMBER.findall(value)
    if len(found) != 1:
        return None
    *whole, last = re.split(r"[.,]", found[0].rstrip(".,"))
    mark = "." if whole and len(last) != _THOUSAND else ""
    return float("".join(whole) + mark + last), value.replace(found[0], "")


def shares(values: Sequence[str]) -> list[float]:
    """How large each figure is drawn; all alike where the numbers do not compare."""
    amounts = [_amount(each) for each in values]
    known = [each for each in amounts if each is not None]
    units = {unit.strip() for _, unit in known}
    most = max((number for number, _ in known), default=0)
    if len(known) != len(values) or len(units) != 1 or not most:
        return [1.0] * len(values)
    return [
        _LEAST_SHARE + (1 - _LEAST_SHARE) * max(0.0, number / most)
        for number, _ in known
    ]


@dataclass(frozen=True)
class _Row:
    """A number at its size with what it counts."""

    point: Point
    value: SetText
    label: SetText
    detail: SetText

    @property
    def height(self) -> float:
        said = self.label.height + self.detail.height
        return max(self.value.height + self.value.size * _TAIL, said) + _ROW_PAD

    @property
    def fits(self) -> bool:
        return self.value.fits and self.label.fits and self.detail.fits

    def drawn(self) -> str:
        """The label at the left foot of the row, the figure at its right."""
        return (
            f'<div class="stat-card" style="height:{self.height:.0f}px">'
            f'<div class="said">'
            f"{line(self.point.body, Look('div', 'plain', self.label.size))}"
            f"{line(self.point.detail, Look('div', 'plain', self.detail.size))}</div>"
            f"{line(self.point.title, Look('div', 'figure value', self.value.size))}"
            "</div>"
        )


def _row(point: Point, share: float, tallest: float) -> _Row:
    size = max(SMALLEST_DISPLAY, round(tallest * share))
    room = Room(_LABEL, max(tallest, _LEAST_ROW) / (2 if point.detail else 1))
    return _Row(
        point,
        fit(point.title, replace(display(size), wrap=False), Room(_VALUE, tallest)),
        fit(point.body, plain(46), room),
        fit(point.detail, plain(38), room),
    )


@dataclass(frozen=True)
class _Rows:
    """The rows of the table, one under the other."""

    rows: tuple[_Row, ...]
    fits: bool = True

    @property
    def height(self) -> float:
        return sum(row.height for row in self.rows)

    def drawn(self, top: float) -> str:
        """The table, starting at ``top``."""
        return (
            f'<div class="figures" data-block data-room="{self.height:.0f}" '
            f'style="{Place(MARGIN, top, _WIDTH).css()}">'
            + "".join(row.drawn() for row in self.rows)
            + "</div>"
        )


def _rows(points: Sequence[Point], room: float) -> _Rows:
    """The rows with the largest figures at which they fit ``room``."""
    sizes = shares([point.title for point in points])
    found = _Rows(())
    for tallest in range(_LARGEST, SMALLEST_DISPLAY - 1, -6):
        found = _Rows(
            tuple(
                _row(point, share, tallest)
                for point, share in zip(points, sizes, strict=True)
            )
        )
        if found.height <= room and all(row.fits for row in found.rows):
            return found
    return replace(found, fits=not points)


@dataclass(frozen=True)
class _Head:
    """The title and the text over the table."""

    title: SetText
    body: SetText

    @property
    def under(self) -> float:
        return TOP + self.title.height + 26

    @property
    def end(self) -> float:
        return self.under + (self.body.height + 30 if self.body.lines else 0)

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    def drawn(self, slide: FamilySlide) -> str:
        """Both, from the top of the slide."""
        return title(slide.heading, self.title, Place(MARGIN, TOP, _WIDTH)) + words(
            slide.body, self.body, Place(MARGIN, self.under, _WIDTH)
        )


def _head(slide: FamilySlide, end: float) -> _Head:
    """The texts, which leave the rows what they need above ``end``."""
    laid = fit(slide.heading, display(150), Room(_WIDTH, 290))
    most = end - TOP - laid.height - 66 - _LEAST_ROW * len(slide.points)
    rooms = [Room(_WIDTH, tall) for tall in (170, most)]
    return _Head(laid, fit_in_one_of(slide.body, plain(44), rooms))


def _table(slide: FamilySlide, foot: float) -> DrawnSlide:
    """The table over ``foot`` pixels of columns, or down to the end of the slide."""
    base = floor_of(slide)
    head = _head(slide, base - foot)
    rows = _rows(slide.points, base - foot - head.end)
    start, shown, shape = head.end, "", {}
    if foot == _FOOT:
        start = max(start, base - foot - rows.height)
    else:
        chart = Chart(base, base - start - rows.height - 40)
        shown, shape = columns(chart, slide.picture, ("mint", "hot"))
    markup = (
        shown
        + head.drawn(slide)
        + rows.drawn(start)
        + tag(slide, over_credit=foot > _FOOT)
        + note(slide)
    )
    credit = credit_place(0, low_credit(slide), 620) if shown else dict(NO_CREDIT)
    return DrawnSlide(
        markup, "tabela-de-numeros", credit | shape, head.fits and rows.fits
    )


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers as a table, over the photo in columns where there is one."""
    feet = (_CHART, _FOOT) if slide.picture else (_FOOT,)
    ways = [lambda own, foot=foot: _table(own, foot) for foot in feet]
    return first_that_fits(slide, ways)


__all__ = ["draw_numbers", "shares"]
