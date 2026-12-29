"""The slide of numbers: a contact sheet with one figure in each frame."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Look,
    Place,
    credit_place,
    label_slot,
    line,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    Point,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .film import frame, unsigned
from .lettering import (
    MARGIN,
    TOP,
    gothic,
    note,
    plain,
    title,
    words,
)

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_CUT, _PAD = 16, 30
_LEAST_ROW, _LARGEST = 250, 300


@dataclass(frozen=True)
class _Cell:
    """One frame of the sheet with its number."""

    point: Point
    place: Place
    value: SetText
    label: SetText
    detail: SetText

    @property
    def fits(self) -> bool:
        taken = self.value.height + self.label.height + self.detail.height
        inside = taken <= (self.place.height or 0)
        return inside and self.value.fits and self.label.fits and self.detail.fits

    def drawn(self, top: float) -> str:
        """The figure over what it counts, in a sheet that starts at ``top``."""
        own = replace(self.place, top=self.place.top - top).css()
        return (
            f'<div class="stat-card" style="{own}">'
            f"{line(self.point.title, Look('div', 'gothic value', self.value.size))}"
            f"{line(self.point.body, Look('div', 'plain said', self.label.size))}"
            f"{line(self.point.detail, Look('div', 'plain said', self.detail.size))}"
            "</div>"
        )


def _places(count: int, top: float, end: float) -> list[Place]:
    """Two frames in a row; the last one of an odd number has a row for itself."""
    rows = (count + 1) // 2
    height = (end - top - _CUT * (rows - 1)) / max(1, rows)
    half = (SLIDE_WIDTH - _CUT) / 2
    found = []
    for at in range(count):
        is_wide = at == count - 1 and count % 2 == 1
        left = 0 if at % 2 == 0 else half + _CUT
        width = SLIDE_WIDTH if is_wide else half
        found.append(Place(left, top + (at // 2) * (height + _CUT), width, height))
    return found


def _cell(point: Point, place: Place, largest: int) -> _Cell:
    width, height = place.width - 2 * _PAD, (place.height or 0) - 30
    said = Room(width, height * (0.26 if point.detail else 0.46))
    label = fit(point.body, plain(46), said)
    detail = fit(point.detail, plain(40), said)
    room = Room(width, height - label.height - detail.height)
    value = fit(point.title, replace(gothic(largest), wrap=False), room)
    return _Cell(point, place, value, label, detail)


def _cells(points: Sequence[Point], top: float, end: float) -> list[_Cell]:
    """The frames of the sheet, with all of the figures at one size."""
    placed = [*zip(points, _places(len(points), top, end), strict=True)]
    size = min((_cell(*each, _LARGEST).value.size for each in placed), default=0)
    return [_cell(*each, size) for each in placed]


@dataclass(frozen=True)
class _Head:
    """The title and the text over the sheet."""

    title: SetText
    body: SetText

    @property
    def under(self) -> float:
        return TOP + 24 + self.title.height

    @property
    def end(self) -> float:
        return self.under + (self.body.height + 30 if self.body.lines else 6)

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    def drawn(self, slide: FamilySlide) -> str:
        """Both, from the top of the slide."""
        return title(slide.heading, self.title, Place(MARGIN, TOP + 10, _WIDTH)) + (
            words(slide.body, self.body, Place(MARGIN, self.under, _WIDTH))
        )


def _head(slide: FamilySlide) -> _Head:
    """The texts, which leave each row of frames what it needs."""
    laid = fit(slide.heading, gothic(170), Room(_WIDTH, 300))
    rows = (len(slide.points) + 1) // 2
    most = floor_of(slide) - TOP - laid.height - rows * _LEAST_ROW - 80
    rooms = [Room(_WIDTH, min(200, most)), Room(_WIDTH, most)]
    return _Head(laid, fit_in_one_of(slide.body, plain(44), rooms))


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers, each in a frame of the photo by night."""
    head, base = _head(slide), floor_of(slide)
    cells = _cells(slide.points, head.end, base)
    sheet = Place(0, head.end, SLIDE_WIDTH, base - head.end).css()
    shown = "".join(
        frame(
            slide.picture if at == 0 else unsigned(slide.picture),
            each.place,
            f"night take-{at + 1}",
        )
        for at, each in enumerate(cells)
    )
    markup = (
        shown
        + head.drawn(slide)
        + f'<div class="sheet" data-block style="{sheet}">'
        + "".join(each.drawn(head.end) for each in cells)
        + "</div>"
        + label_slot(0, 0)
        + note(slide)
    )
    fits = head.fits and all(each.fits for each in cells)
    credit = credit_place(SLIDE_WIDTH - 560, 0, 560) if slide.picture else NO_CREDIT
    return DrawnSlide(markup, "contato", credit, fits)


__all__ = ["draw_numbers"]
