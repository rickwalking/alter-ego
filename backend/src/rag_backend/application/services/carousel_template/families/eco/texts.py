"""The slides with a title and a text, in three compositions that take turns."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Place,
    Room,
    SetText,
    drawing,
    first_that_fits,
    fit,
    line_width,
)

from .echoes import Fading, Slope, Valley, falling, running
from .lettering import (
    MARGIN,
    TALL,
    TOP,
    WIDTH,
    Setting,
    fat,
    lead_of,
    note,
    tag,
    tall_for,
    title,
)
from .marks import Marks, marks_of
from .ridge import Gap, Node, Ridge, level_ridge, ridge_of, shallowest
from .scene import Lens, arch, bare, low_text, rising, sinking
from .standing import Stand, standing
from .struck import draw_struck
from .voice import echo_word, statement, struck_rule

_CLEAR = 44
_MIDDLE = SLIDE_WIDTH / 2
_LEAST_LETTERS, _LEAST_VALLEY = 200, 300
_TITLE_ROOMS = (330, 230, 170, 120)
_PHOTO, _ROOF = 300, 90
_MOST_TITLE, _LEAST_TITLE, _NEAR = 680, 380, 26
_WIDER, _NOT_LOWER = (1.7, 1.55, 1.4, 1.25, 1.1), 0.94
_UNEVEN = 1.2
"""How much longer than the mean the longest line of a title may be."""

_ECHO_ROOM = 190


def _finished(slide: FamilySlide, parts: tuple[str, ...]) -> str:
    return "".join(parts) + tag() + note(slide)


def _titled(slide: FamilySlide, laid: SetText) -> str:
    """The title at the top, as ``laid``."""
    return title(slide.heading, laid, Place(MARGIN, TOP, WIDTH))


def _behind(slide: FamilySlide, ridge: Ridge, low: float) -> tuple[str, dict[str, str]]:
    """The photo from ``ridge`` to a hill in front at ``low``, or the ridge alone."""
    if not slide.picture:
        return bare(ridge)
    front = ridge_of(slide.number, [Node(_MIDDLE, low, 0)])
    return Lens(ridge, front).drawn(slide.picture)


def _over_letters(slide: FamilySlide, ridge: Ridge) -> tuple[SetText, Stand]:
    """The title as large as it leaves room for letters under it, and their place."""
    for room in _TITLE_ROOMS:
        laid = fit(slide.heading, fat(112), Room(WIDTH, room))
        stand = Stand(ridge, MARGIN, SLIDE_WIDTH - MARGIN, TOP + laid.height + 42)
        if stand.least >= _LEAST_LETTERS:
            break
    return laid, stand


def _standing(slide: FamilySlide) -> DrawnSlide:
    """What the text says loudest stands on the hill line, in the colour of the hill."""
    text = low_text(slide, 300)
    photo = _PHOTO if slide.picture else 0
    ridge = ridge_of(
        slide.number, [Node(_MIDDLE, text.top - _CLEAR - photo - 10, 0.05)]
    )
    shown, variables = _behind(slide, ridge, text.top - _CLEAR)
    laid, stand = _over_letters(slide, ridge)
    said = statement(slide) or echo_word(slide)
    fits = laid.fits and text.laid.fits and stand.least >= _LEAST_LETTERS
    shown += drawing(standing(said, stand)) if said and fits else ""
    markup = _finished(slide, (shown, _titled(slide, laid), text.drawn(slide.body)))
    name = "de-pe-virado" if statement(slide) and slide.turn % 2 else "de-pe"
    return DrawnSlide(markup, name, variables, fits and bool(said))


def _valley(slide: FamilySlide) -> DrawnSlide:
    """A deep valley with the word that falls into it, or with a photo as its lake."""
    word = echo_word(slide)
    laid = fit(slide.heading, fat(112), Room(WIDTH, 340))
    text = low_text(slide, 300)
    end, low = TOP + laid.height, text.top - _CLEAR
    ridge = ridge_of(slide.number, [Node(_MIDDLE, low, 1.5, -1.5)])
    if slide.picture:
        roof = max(end + _CLEAR, shallowest(slide.number) - _ROOF)
        shown, variables = Lens(arch(slide.number, roof), ridge).drawn(slide.picture)
    else:
        shown, variables = bare(ridge)
        called = drawing(falling(word, Valley(ridge, _MIDDLE, end + 56)))
        shown += called if word else rising(ridge, end)
    markup = _finished(slide, (shown, _titled(slide, laid), text.drawn(slide.body)))
    fits = laid.fits and text.laid.fits and low - end >= _LEAST_VALLEY
    return DrawnSlide(markup, "vale", variables, fits)


def _wave(slide: FamilySlide) -> DrawnSlide:
    """The title as large as the sky, and its sound that sinks into the ground."""
    text = low_text(slide, 330, 50)
    high = shallowest(slide.number)
    laid = fit(slide.heading, fat(190), Room(WIDTH, high - TOP - _CLEAR))
    end = TOP + laid.height
    ridge = level_ridge(
        slide.number,
        Gap(end + _NEAR, text.top - _CLEAR, middle=max(high, end + _CLEAR)),
    )
    shown, variables = _behind(slide, ridge, text.top - _CLEAR)
    shown += "" if slide.picture else sinking(ridge, text.top)
    markup = _finished(slide, (shown, _titled(slide, laid), text.drawn(slide.body)))
    fits = laid.fits and text.laid.fits and text.top - high >= _CLEAR
    return DrawnSlide(markup, "onda", variables, fits)


def _narrow(slide: FamilySlide) -> DrawnSlide:
    """The title itself as narrow capitals, as large as the sky."""
    word = echo_word(slide)
    text = low_text(slide, 330, 50 if word or slide.picture else 60)
    room = _PHOTO if slide.picture else _ECHO_ROOM if word else _CLEAR + 10
    low = text.top - room
    ridge = ridge_of(slide.number, [Node(_MIDDLE, low, -0.1)])
    laid = _tall_title(slide, ridge, low)
    shown, variables = _behind(slide, ridge, text.top - _CLEAR)
    if word and not slide.picture:
        along = Slope(ridge, MARGIN - 24, SLIDE_WIDTH - 20)
        shown += drawing(
            running(word, along, Fading(120, 0.74, 5, f"echo-{slide.number}"))
        )
    markup = _finished(
        slide, (shown, laid.drawn(slide.heading), text.drawn(slide.body))
    )
    fits = laid.set.fits and text.laid.fits
    variables |= {"--wide": f"{laid.wide:g}"} | lead_of(slide.heading)
    return DrawnSlide(markup, "estreito", variables, fits)


def _tall_title(slide: FamilySlide, ridge: Ridge, low: float) -> _TallTitle:
    """The title at the largest size at which its lines stay over the hill line."""
    for room in range(int(min(_MOST_TITLE, low - TOP)), _LEAST_TITLE, -20):
        laid = _widened(slide.heading, room)
        whole = line_width(slide.heading, TALL, laid.set.size) * laid.wide
        across = whole / max(1, laid.set.lines) * _UNEVEN
        right = min(MARGIN + across, SLIDE_WIDTH - MARGIN)
        if laid.end + _NEAR <= ridge.highest(MARGIN, right):
            break
    return laid


@dataclass(frozen=True)
class _TallTitle:
    """A title in narrow capitals, drawn ``wide`` times as wide as the font has them."""

    set: SetText
    wide: float
    marks: Marks

    @property
    def top(self) -> float:
        """Where the lines start, so that an accent of the first stays under the top."""
        return TOP + self.marks.above(self.marks.leading) * self.set.size

    @property
    def end(self) -> float:
        under = self.marks.below(self.marks.leading) * self.set.size
        return self.top + self.set.height + under

    def drawn(self, text: str) -> str:
        """The title in the sky."""
        place = Place(MARGIN, self.top, WIDTH / self.wide)
        return Setting(self.set, place, "tall title").drawn(text, "h2")


def _widened(text: str, room: float) -> _TallTitle:
    """The title as wide as it can be drawn without becoming much lower."""
    style, marks = tall_for(text, 440), marks_of(text)
    spill = marks.above(marks.leading) + marks.below(marks.leading)
    room -= spill * style.largest
    plain = _TallTitle(fit(text, style, Room(WIDTH, room)), 1, marks)
    for wide in _WIDER:
        laid = fit(text, style, Room(WIDTH / wide, room))
        if laid.fits and laid.size >= plain.set.size * _NOT_LOWER:
            return _TallTitle(laid, wide, marks)
    return plain


def _plain(slide: FamilySlide) -> DrawnSlide:
    """The title and the text without a photo, for the longest ones."""
    return _narrow(replace(slide, picture=None))


_TURNS = (_standing, _narrow, _valley)


def _plain_wave(slide: FamilySlide) -> DrawnSlide:
    """The title across the sky, where it is too long for the narrow capitals."""
    return _wave(replace(slide, picture=None))


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A slide with a title and a text: what it says decides, and then its turn."""
    turn = slide.turn % len(_TURNS)
    ways = [_TURNS[turn], *([_wave] if turn == 0 else []), _plain, _plain_wave]
    if statement(slide):
        ways.insert(0, _standing)
    if struck_rule(slide):
        ways.insert(0, draw_struck)
    return first_that_fits(slide, ways)


__all__ = ["draw_text"]
