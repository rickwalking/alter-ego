"""The slides with a title and a text: a scene, two frames or a title card."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    drawing,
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
    fit,
    fit_in_one_of,
)

from .film import REEL, frame, reel, unsigned
from .lettering import (
    MARGIN,
    TOP,
    fit_spoken,
    gothic,
    note,
    plain,
    spoken,
    tag,
    title,
    words,
)

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_CUT = 18
"""The black between two frames."""

_LEAST_SCENE, _LEAST_FRAME = 430, 380
_STRIP = 430
_CARD, _CARD_PAD = 40, 56


def _credit(slide: FamilySlide) -> dict[str, str]:
    return credit_place(0, 0, 620) if slide.picture else dict(NO_CREDIT)


def _scene(slide: FamilySlide) -> DrawnSlide:
    """One wide shot with the title as its subtitle, and the text under the picture."""
    text = fit(slide.body, plain(54), Room(_WIDTH, 400))
    end = floor_of(slide) - (text.height + 100 if text.lines else 0)
    said = fit_spoken(slide.heading, 92, Room(SLIDE_WIDTH - 80, 340))
    place = Place(40, end - said.height - 44, SLIDE_WIDTH - 80)
    markup = (
        frame(slide.picture, Place(0, 0, SLIDE_WIDTH, end))
        + spoken(slide.heading, said, place)
        + words(slide.body, text, Place(MARGIN, end + 46, _WIDTH))
        + tag(0)
        + note(slide)
    )
    fits = said.fits and text.fits and end - said.height >= _LEAST_SCENE
    return DrawnSlide(markup, "cena", _credit(slide), fits)


def _two_frames(slide: FamilySlide) -> DrawnSlide:
    """The same scene from afar and from close, each with what is said in it."""
    base, room = floor_of(slide), Room(SLIDE_WIDTH - 80, 400)
    asked = fit_spoken(slide.heading, 84, room)
    told = fit_spoken(slide.body, 50, room)
    spare = (base - _CUT - asked.height - told.height) / 2
    middle = max(_LEAST_FRAME, asked.height + spare)
    low = Place(0, middle + _CUT, SLIDE_WIDTH, base - middle - _CUT)
    markup = (
        frame(slide.picture, Place(0, 0, SLIDE_WIDTH, middle))
        + frame(unsigned(slide.picture), low, "close")
        + spoken(
            slide.heading, asked, Place(40, middle - asked.height - 36, room.width)
        )
        + spoken(slide.body, told, Place(40, base - told.height - 44, room.width))
        + tag(0)
        + note(slide)
    )
    fits = asked.fits and told.fits and spare >= _LEAST_SPARE
    return DrawnSlide(markup, "dois-quadros", _credit(slide), fits)


_LEAST_SPARE = 190
"""What a frame shows over its subtitle: a photo without it says nothing."""


def _border(top: float, bottom: float) -> str:
    """The double line around a title card."""
    return drawing(
        "".join(
            f'<rect class="border" x="{_CARD + by}" y="{top + by}" '
            f'width="{SLIDE_WIDTH - 2 * (_CARD + by)}" '
            f'height="{bottom - top - 2 * by}" stroke-width="{thick}"/>'
            for by, thick in ((0, 6), (16, 2))
        )
    )


def _card(slide: FamilySlide) -> DrawnSlide:
    """A title card as silent films have them, under a strip of the photo."""
    strip = _STRIP if slide.picture else 0
    top, bottom = strip + _CARD, floor_of(slide) - _CARD
    left, tall = _CARD + _CARD_PAD, bottom - top - 2 * _CARD_PAD
    inner = SLIDE_WIDTH - 2 * left
    laid = fit(slide.heading, gothic(250), Room(inner, tall * 0.55))
    text = fit(slide.body, plain(60), Room(inner, tall - laid.height - 40))
    gap = 40 if text.lines else 0
    start = top + _CARD_PAD + (tall - laid.height - gap - text.height) / 2
    markup = (
        (frame(slide.picture, Place(0, 0, SLIDE_WIDTH, strip)) if strip else "")
        + _border(top, bottom)
        + title(slide.heading, laid, Place(left, start, inner))
        + words(slide.body, text, Place(left, start + laid.height + gap, inner))
        + label_slot(0, 64 if strip else 0)
        + note(slide)
    )
    return DrawnSlide(markup, "letreiro", _credit(slide), laid.fits and text.fits)


def _reel(slide: FamilySlide) -> DrawnSlide:
    """A long text on the bare film."""
    left, base = REEL + 10, floor_of(slide)
    width = SLIDE_WIDTH - 2 * left
    laid = fit(slide.heading, gothic(200), Room(width, 420))
    under = TOP + laid.height + 40
    text = fit_in_one_of(
        slide.body, plain(60), [Room(width, base - under - end) for end in (200, 60)]
    )
    top = max(TOP, (base - laid.height - 40 - text.height) / 2)
    markup = (
        reel(base)
        + title(slide.heading, laid, Place(left, top, width))
        + words(slide.body, text, Place(left, top + laid.height + 40, width))
        + label_slot(REEL, 0)
        + note(slide)
    )
    return DrawnSlide(markup, "pelicula", dict(NO_CREDIT), laid.fits and text.fits)


_TURNS = (_scene, _two_frames, _card)
_WITHOUT_PHOTO = (_reel, _card)


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A slide with a title and a text."""
    turns = _TURNS if slide.picture else _WITHOUT_PHOTO
    return first_that_fits(slide, (turns[slide.turn % len(turns)], _reel))


__all__ = ["draw_text"]
