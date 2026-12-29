"""The slides with a list: a frame for each point, or the credits of a film."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    label_slot,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
)

from .credits import CREDITS
from .film import frame, unsigned
from .lettering import (
    SMALLEST_PLAIN,
    TOP,
    fit_spoken,
    note,
)
from .listing import Line, lay_head

_CUT, _STEPS = 14, 20


def _spoken_points(slide: FamilySlide, height: float) -> tuple[list[Line], bool]:
    """The points as subtitles, all at the size at which each fits its frame."""
    room = Room(SLIDE_WIDTH - 44, 2 * height)
    lines: list[Line] = []
    for step in range(_STEPS + 1):
        sizes = (round(66 - step), round(48 - step * 0.7))
        lines = [
            Line(
                each,
                fit_spoken(each.title, sizes[0], room),
                fit_spoken(each.body, max(SMALLEST_PLAIN, sizes[1]), room),
            )
            for each in slide.points
        ]
        if all(each.fits and each.stacked <= height for each in lines):
            return lines, True
    return lines, not lines


def _takes(slide: FamilySlide, top: float, height: float) -> str:
    """The frames behind the points, each with another piece of the photo."""
    return "".join(
        frame(
            slide.picture if at == 0 else unsigned(slide.picture),
            Place(0, top + at * (height + _CUT), SLIDE_WIDTH, height),
            f"take-{at + 1}",
        )
        for at in range(len(slide.points))
    )


def _frames(slide: FamilySlide) -> DrawnSlide:
    """A frame of the photo for each point, one under the other."""
    base, count = floor_of(slide), max(1, len(slide.points))
    head = lay_head(slide, TOP + 10, count * _LEAST_FRAME)
    height = (base - head.end - _CUT * (count - 1)) / count
    lines, fits = _spoken_points(slide, height - _SEEN)
    place = Place(20, head.end, SLIDE_WIDTH - 40).css()
    markup = (
        _takes(slide, head.end, height)
        + head.drawn(slide)
        + f'<div class="points frames" data-block data-room="{base - head.end:.0f}" '
        f'style="{place};gap:{_CUT}px">'
        + "".join(each.drawn(height, "<br />") for each in lines)
        + "</div>"
        + label_slot(0, 0)
        + note(slide)
    )
    credit = credit_place(SLIDE_WIDTH - 560, 0, 560) if slide.picture else NO_CREDIT
    return DrawnSlide(markup, "quadros", credit, head.fits and fits)


_LEAST_FRAME, _SEEN = 172, 56
"""The least height of a frame, and what it shows over its subtitles."""


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """A slide with a list of three or four items."""
    ways = CREDITS if slide.turn % 2 else (_frames, *CREDITS)
    return first_that_fits(slide, ways)


__all__ = ["draw_points"]
