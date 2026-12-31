"""Somebody's words in the night sky, over a roof with a cat on it."""

from __future__ import annotations

import html
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Quote,
    Room,
    SetText,
    drawing,
    first_that_fits,
    fit,
    text_block,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Building,
    Stand,
    Street,
    drawn,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import Busy

from .lettering import MARGIN, TOP, WIDTH, plain, serif, signs
from .photos import Shown, board
from .valley import FOOT, View, ground, sky_of

_GAP = 28
_ROOF_ROOM, _PHOTO_ROOM = 330, 420
_CLOSE, _HIGHEST = 1.4, 860
"""How near the house is, and the highest place of its roof."""

_CAT_ROOM, _SEAT = 400, (268, 50)
"""What the cat needs under the words, and where it sits in the drawing of the house."""


@dataclass(frozen=True)
class _Said:
    """The words of a quote and the texts around them, one under the other."""

    slide: FamilySlide
    quote: Quote
    bottom: float

    def _laid(self) -> tuple[SetText, SetText, SetText, SetText]:
        title = fit(self.slide.heading, plain(46), Room(WIDTH, 170))
        author = fit(self.quote.author, plain(42), Room(WIDTH, 110))
        body = fit(self.slide.body, plain(38), Room(WIDTH, 620))
        others = title.height + author.height + body.height + 3 * _GAP
        room = Room(WIDTH, self.bottom - TOP - others)
        words = fit(f"“{self.quote.words}”", serif(88, 40), room)
        return title, words, author, body

    def drawn(self) -> tuple[str, float, bool]:
        """The texts, where they end, and whether they fit."""
        title, words, author, body = self._laid()
        top = TOP
        markup = text_block(
            self.slide.heading,
            Look("h2", "plain title asks", title.size),
            Place(MARGIN, top, WIDTH, title.height),
        )
        top += title.height + (_GAP if title.lines else 0)
        said = html.escape(self.quote.words)
        place = Place(MARGIN, top, WIDTH)
        if said:
            markup += (
                f'<blockquote class="serif quoted" data-block '
                f'data-room="{words.height:.0f}" style="{place.css()};'
                f'font-size:{words.size}px">“{said}”</blockquote>'
            )
            top += words.height + _GAP
        if self.quote.author:
            markup += (
                f'<p class="plain author" data-block data-room="{author.height:.0f}" '
                f'style="{Place(MARGIN, top, WIDTH).css()};'
                f'font-size:{author.size}px">{html.escape(self.quote.author)}</p>'
            )
            top += author.height + _GAP
        markup += text_block(
            self.slide.body,
            Look("p", "plain words", body.size),
            Place(MARGIN, top, WIDTH, body.height),
        )
        end = top + body.height
        laid = all(each.fits for each in (title, words, author, body))
        return markup, end, laid and end <= self.bottom


def _roof(view: View) -> str:
    """The upper part of a house close by, with a cat beside its chimney."""
    house = drawn(Building.NARROW)
    has_cat = FOOT - view.free > _CAT_ROOM
    top = max(view.free + (_CAT_ROOM - 180 if has_cat else 50), _HIGHEST)
    left = SLIDE_WIDTH - house.width * _CLOSE - 60
    foot = top + house.height * _CLOSE
    near = placed(Building.NARROW, Stand(left, foot, _CLOSE, view.lights, "--paper"))
    if not has_cat:
        return near
    seat = Stand(left + _SEAT[0] * _CLOSE - 100, top + _SEAT[1] * _CLOSE, 1)
    return near + placed(Street.CAT, seat)


def _behind(view: View, room: float) -> Shown:
    """What stands under the words: the photo on a board, a roof, or the street."""
    end, street = view.free, ground(view.slide)
    if view.slide.picture and room == _PHOTO_ROOM:
        tall = FOOT - 124 - end - 66
        wide = min(860.0, tall * 2.6)
        place = Place((SLIDE_WIDTH - wide) / 2, end + 66, wide, tall, -0.8)
        shown = board(view.slide, place)
        return replace(shown, behind=shown.behind + street)
    behind = _roof(view) if room >= _ROOF_ROOM else street
    return Shown(behind, "", "", dict(NO_CREDIT))


def _spoken(slide: FamilySlide, room: float) -> DrawnSlide:
    """The words over ``room`` pixels of night."""
    said, end, fits = _Said(slide, slide.quote or Quote(""), FOOT - room).drawn()
    view = View(slide, end, sky_of(slide), (Busy(250, SLIDE_WIDTH, end),))
    shown = _behind(view, room)
    markup = (
        drawing(view.drawn() + shown.behind)
        + shown.photo
        + shown.over
        + said
        + signs(slide)
    )
    ink = {"--ink": f"var(--on-{view.sky})"}
    return DrawnSlide(markup, "no-telhado", ink | shown.credit, fits)


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """The words of somebody else."""
    rooms = (_PHOTO_ROOM, _ROOF_ROOM, 24) if slide.picture else (_ROOF_ROOM, 24)
    ways = [lambda own, room=room: _spoken(own, room) for room in rooms]
    return first_that_fits(slide, ways)


__all__ = ["draw_quote"]
