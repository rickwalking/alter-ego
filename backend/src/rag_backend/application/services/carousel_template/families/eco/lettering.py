"""The three faces: fat letters speak, narrow ones shout and plain ones tell."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
    Face,
    FamilySlide,
    Look,
    Place,
    SetText,
    Type,
    label_slot,
    notice_strip,
    source_strip,
    text_block,
)

from .marks import marks_of

FAT = Face("Titan One", 400, "titan-one-400.json")
TALL = Face("Six Caps", 400, "six-caps-400.json", capitals=True, spacing=0.02)
PLAIN = Face("Hanken Grotesk", 600, "hanken-grotesk-600.json")
_FAT_LEADING, _TALL_LEADING, _PLAIN_LEADING = 0.98, 1.22, 1.2
"""The line heights of ``.fat``, ``.tall`` and ``.plain`` in ``template.css``."""

SMALLEST_FAT, SMALLEST_TALL, SMALLEST_PLAIN = 50, 120, 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

MARGIN, TOP = 70, 86
"""What stays free at the sides and over the title, where a person's label goes."""

WIDTH = SLIDE_WIDTH - 2 * MARGIN
_LABEL_TOP = 14


def fat(largest: int, smallest: int = SMALLEST_FAT) -> Type:
    """The face of the voice, at the largest size that fits between these."""
    return Type(FAT, _FAT_LEADING, largest, smallest)


def tall(largest: int, smallest: int = SMALLEST_TALL) -> Type:
    """The narrow capitals, at the largest size that fits between these."""
    return Type(TALL, _TALL_LEADING, largest, smallest)


def plain(largest: int, smallest: int = SMALLEST_PLAIN) -> Type:
    """The text face, at the largest size that fits between these."""
    return Type(PLAIN, _PLAIN_LEADING, largest, smallest)


@dataclass(frozen=True)
class Setting:
    """A text at its size and where it starts, in the look ``name`` of the family."""

    laid: SetText
    place: Place
    name: str = ""

    def drawn(self, text: str, tag_name: str) -> str:
        """``text`` as an element as tall as it needs."""
        left, top, width = self.place.left, self.place.top, self.place.width
        own = Place(left, top, width, self.laid.height)
        return text_block(text, Look(tag_name, self.name, self.laid.size), own)


def title(text: str, laid: SetText, place: Place) -> str:
    """A title in fat letters; ``place`` says where, not how tall."""
    return Setting(laid, place, "fat title").drawn(text, "h2")


def words(text: str, laid: SetText, place: Place) -> str:
    """A text on the hill."""
    return Setting(laid, place, "plain words low").drawn(text, "p")


def tag() -> str:
    """Where a person's label goes: over the title."""
    return label_slot(MARGIN, _LABEL_TOP)


def note(slide: FamilySlide) -> str:
    """The strip with the source of the slide."""
    return source_strip(slide, plain(SMALLEST_PLAIN), MARGIN)


def notice(slide: FamilySlide) -> str:
    """The strip with what a company has to say on the last slide."""
    return notice_strip(slide, plain(SMALLEST_PLAIN), MARGIN)


def tall_for(text: str, largest: int, smallest: int = SMALLEST_TALL) -> Type:
    """The narrow capitals with lines as far apart as the accents of ``text`` need."""
    return replace(tall(largest, smallest), leading=marks_of(text).leading)


def lead_of(text: str) -> dict[str, str]:
    """The variable with the line height of ``.tall`` for ``text``."""
    return {"--lead": f"{marks_of(text).leading:g}"}


__all__ = [
    "FAT",
    "MARGIN",
    "PLAIN",
    "SMALLEST_FAT",
    "SMALLEST_PLAIN",
    "SMALLEST_TALL",
    "TALL",
    "TOP",
    "WIDTH",
    "Setting",
    "fat",
    "lead_of",
    "note",
    "notice",
    "plain",
    "tag",
    "tall",
    "tall_for",
    "title",
    "words",
]
