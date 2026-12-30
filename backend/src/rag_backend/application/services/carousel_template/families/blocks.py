"""The pieces every design family builds its slides from.

They carry what the editor and the export look for: a text stands alone in its block, a
list item is a ``feature-item``, a number a ``stat-card``, and the picture has the place
that filters, backgrounds and credits are drawn on.
"""

from __future__ import annotations

import html
from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    Picture,
    Point,
)
from rag_backend.application.services.carousel_template.helpers import (
    _plain_text_for_attribute,
    _render_inline,
)
from rag_backend.domain.constants import LANGUAGE_EN

SLIDE_WIDTH, SLIDE_HEIGHT = 1080, 1350
_SOURCE, _SOURCE_EN = "Fonte:", "Source:"


@dataclass(frozen=True)
class Place:
    """Where a block lies, in pixels of the slide, and how far it is turned."""

    left: float
    top: float
    width: float
    height: float | None = None
    turn: float = 0

    def css(self) -> str:
        """The place as rules; a block turns around its own top left corner."""
        height = "" if self.height is None else f";height:{self.height:.0f}px"
        turned = f";rotate:{self.turn:g}deg" if self.turn else ""
        return (
            f"left:{self.left:.0f}px;top:{self.top:.0f}px;"
            f"width:{self.width:.0f}px{height}{turned}"
        )


@dataclass(frozen=True)
class Look:
    """The element, the class and the type size of a text."""

    tag: str
    name: str
    size: int


def text_block(text: str, look: Look, place: Place) -> str:
    """One text in a block of its own; nothing for an empty text.

    ``height`` is the room it has: the export refuses a slide where it takes more.
    """
    if not text:
        return ""
    room = "" if place.height is None else f' data-room="{place.height:.0f}"'
    own = Place(place.left, place.top, place.width, turn=place.turn).css()
    return (
        f'<{look.tag} class="{look.name}" data-block{room} '
        f'style="{own};font-size:{look.size}px">{_render_inline(text)}</{look.tag}>'
    )


def source_block(slide: FamilySlide, look: Look, place: Place) -> str:
    """The name of the slide's source, after the word for it in its language."""
    if not slide.source:
        return ""
    lead = _SOURCE_EN if slide.language == LANGUAGE_EN else _SOURCE
    return (
        f'<{look.tag} class="{look.name}" data-block style="{place.css()};'
        f'font-size:{look.size}px">{lead} {_render_inline(slide.source)}</{look.tag}>'
    )


def line(text: str, look: Look) -> str:
    """A text inside another block, such as the title of a list item."""
    if not text:
        return ""
    return (
        f'<{look.tag} class="{look.name}" style="font-size:{look.size}px">'
        f"{_render_inline(text)}</{look.tag}>"
    )


def picture_block(picture: Picture | None, place: Place, name: str = "") -> str:
    """The picture in its place, with room for a shade; nothing without a picture.

    ``.slide-presentation`` is where a person's shade is drawn: over the picture only.
    """
    if picture is None:
        return ""
    alt = html.escape(_plain_text_for_attribute(picture.alt), quote=True)
    whole = " data-whole" if picture.is_whole else ""
    given = f" {name}" if name else ""
    credit = (
        f'<div class="cover-card-credit">{html.escape(picture.credit)}</div>'
        if picture.credit
        else ""
    )
    return (
        f'<div class="place{given}"{whole} style="{place.css()}">'
        f'<div class="slide-artwork"><img src="{html.escape(picture.src, quote=True)}" '
        f'alt="{alt}" /><div class="slide-presentation"></div></div>{credit}</div>'
    )


def label_slot(left: float, top: float) -> str:
    """Where the label a person adds to a slide is drawn, off every text."""
    return (
        f'<div class="tag" style="left:{left:.0f}px;top:{top:.0f}px">'
        '<div class="slide-presentation-copy"></div></div>'
    )


def credit_place(left: float, top: float, width: float) -> dict[str, str]:
    """Where the author of a photo a person chose is named: on the photo, off the texts.

    It takes two lines at most, which are 60 pixels.
    """
    return {
        "--credit-left": f"{left:.0f}px",
        "--credit-top": f"{top:.0f}px",
        "--credit-width": f"{width:.0f}px",
    }


NO_CREDIT = {"--credit-show": "none"}
"""For a slide whose photo gave way to its texts: its author is not named either."""


def drawing(inner: str) -> str:
    """Shapes on the whole slide, which a reader does not need described."""
    return (
        f'<svg class="shapes" viewBox="0 0 {SLIDE_WIDTH} {SLIDE_HEIGHT}" '
        f'aria-hidden="true">{inner}</svg>'
    )


@dataclass(frozen=True)
class ItemSizes:
    """The type sizes all items of one list share."""

    title: int
    body: int


def listed(point: Point, sizes: ItemSizes, extra: Mapping[str, str]) -> str:
    """A list item inside; ``extra`` goes ``before`` and ``between`` its texts."""
    return (
        f"{extra.get('before', '')}"
        f"{line(point.title, Look('div', 'item-title', sizes.title))}"
        f"{extra.get('between', '')}"
        f"{line(point.body, Look('div', 'item-body', sizes.body))}"
    )


__all__ = [
    "NO_CREDIT",
    "SLIDE_HEIGHT",
    "SLIDE_WIDTH",
    "ItemSizes",
    "Look",
    "Place",
    "credit_place",
    "drawing",
    "label_slot",
    "line",
    "listed",
    "picture_block",
    "source_block",
    "text_block",
]
