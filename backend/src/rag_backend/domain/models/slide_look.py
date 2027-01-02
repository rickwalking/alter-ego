"""How a person made a slide look: its background, shade, label and text styles.

A slide nobody styled has no such record, so its files and hashes stay as they were.
What cannot be read as a look counts as none: a slide is always drawn.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from rag_backend.domain.constants.carousel import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.models.author_identity import (
    NO_PHOTO,
    PublicHandle,
    PublicName,
    PublicSite,
)
from rag_backend.domain.slide_fonts import FamilyName
from rag_backend.domain.text_sizes import TEXT_SIZES_KEY, with_text_sizes

LOOK_KEY = "look"
STYLING_KEYS = (TEXT_SIZES_KEY, LOOK_KEY)
"""What a person set on a slide by hand, beside its texts."""

LOOK_VERSION = 1
LABEL_MAX_CHARS = 28
MAX_STYLED_TEXTS = 60
MAX_STYLED_WORDS = 12
CHOSEN_PICTURES_DIR = "chosen"
"""The folder, beside the pictures of the slides, of those a person chose."""
EARLIER_PICTURES_DIR = "earlier"
"""The folder of the pictures of slides that another one replaced."""

Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-f]{6}$", to_lower=True)]
Percent = Annotated[int, Field(ge=0, le=100)]
Strength = Annotated[int, Field(ge=0, le=200)]
Angle = Annotated[int, Field(ge=0, lt=360)]
Weight = Literal[100, 200, 300, 400, 500, 600, 700, 800, 900]
Path = Annotated[
    str, StringConstraints(pattern=r"^\w{1,40}(?:\[\d{1,2}\]\.\w{1,40})?$")
]
Part = Annotated[
    str, StringConstraints(pattern=r"^\w{1,40}(?:\[\d{1,2}\])?$", max_length=44)
]
"""A text, a whole item of a list, the label or the drawing."""

LabelText = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=LABEL_MAX_CHARS)
]
Words = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Language = Literal["pt", "en"]
PictureName = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}\.(?:jpg|webp)$")]
AUTHOR_MAX_CHARS = 60
"""As much as fits beside the picture with the words around it."""
Author = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=AUTHOR_MAX_CHARS),
]
Licence = Annotated[
    str,
    StringConstraints(
        pattern=r"^(?:CC BY \d\.\d(?: [a-z-]{2,8})?|CC0|Public domain|Pexels|Pixabay)$"
    ),
]
"""Pexels and Pixabay have a licence of their own, with the name of the library."""
_PHOTO_PAGES = "|".join((
    r"commons\.wikimedia\.org/wiki",
    r"www\.flickr\.com/photos",
    r"www\.rawpixel\.com/image",
    r"stocksnap\.io/photo",
    r"images\.nasa\.gov/details",
    r"clevelandart\.org/art",
    r"www\.pexels\.com",
    r"pixabay\.com",
))
PhotoPage = Annotated[
    str,
    StringConstraints(pattern=rf"^https://(?:{_PHOTO_PAGES})/\S+$", max_length=1000),
]


class _Part(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PhotoCredit(_Part):
    """Who took a photo of others, how it may be used, and the page that says so."""

    author: Author
    licence: Licence
    page: PhotoPage


class Backdrop(_Part):
    """What lies behind the texts.

    ``picture`` is one a person chose in the place of the slide's own; ``credit`` is
    its author when it is a photo of others.
    ``focus_x`` and ``focus_y`` say which point of the picture stays in view; without
    them it is the template's own.
    """

    source: Literal["picture", "gradient", "flat"] = "picture"
    picture: PictureName | None = None
    credit: PhotoCredit | None = None
    color: Color = "#101418"
    color_to: Color = "#2b3440"
    angle: Angle = 180
    focus_x: Percent | None = None
    focus_y: Percent | None = None
    zoom: Annotated[int, Field(ge=100, le=300)] = 100
    brightness: Strength = 100
    contrast: Strength = 100
    saturation: Strength = 100
    blur: Annotated[int, Field(ge=0, le=20)] = 0
    effect: Literal["none", "dots"] = "none"


class Shade(_Part):
    """A colour over the picture: none at ``start``, ``strength`` at ``end``."""

    color: Color = "#000000"
    strength: Percent = 80
    angle: Angle = 180
    start: Percent = 30
    end: Percent = 100


class TextStyle(_Part):
    """What a person changed about one whole text."""

    family: FamilyName | None = None
    weight: Weight | None = None
    italic: bool | None = None
    color: Color | None = None
    align: Literal["left", "center", "right"] | None = None


class WordStyle(_Part):
    """What a person changed about some words of a text.

    ``nth`` tells which of several equal words. When the words are gone, so is the
    style.
    """

    words: Words
    nth: Annotated[int, Field(ge=1, le=20)] = 1
    bold: bool | None = None
    italic: bool | None = None
    color: Color | None = None


class Label(_Part):
    """One to three words in a block of colour above the title."""

    pt: LabelText = ""
    en: LabelText = ""
    color: Color = "#e11d2e"


class Colors(_Part):
    """The colours a person gave a slide's own parts, for all of its texts and items.

    ``accent`` is for icons, numbers and highlighted words, ``boxes`` for what lies
    under a list or a label. ``ground`` is for a template without a picture; the others
    have a backdrop.
    """

    text: Color | None = None
    accent: Color | None = None
    boxes: Color | None = None
    ground: Color | None = None


class PartColors(_Part):
    """The colours of one item of a list, in the place of those of the whole slide."""

    accent: Color | None = None
    boxes: Color | None = None


class Signature(_Part):
    """Who signs this carousel, where a person wrote it on the last slide.

    A part that is None is the persona's or the studio's own; an empty one is left out.
    """

    name: PublicName | None = None
    handle: PublicHandle | None = None
    website: PublicSite | None = None
    photo: PictureName | Literal["none"] | None = None

    @property
    def photo_file(self) -> str | None:
        """The file of the chosen photo; empty for no photo, None for the own one."""
        if self.photo is None:
            return None
        return "" if self.photo == NO_PHOTO else chosen_file(self.photo)


TextStyles = Annotated[dict[Path, TextStyle], Field(max_length=MAX_STYLED_TEXTS)]
WordStyles = Annotated[
    dict[Path, Annotated[list[WordStyle], Field(max_length=MAX_STYLED_WORDS)]],
    Field(max_length=MAX_STYLED_TEXTS),
]


class Move(_Part):
    """How far a person moved a part, in pixels of the 1080x1350 file."""

    x: Annotated[int, Field(ge=-1080, le=1080)] = 0
    y: Annotated[int, Field(ge=-1350, le=1350)] = 0


Moves = Annotated[dict[Part, Move], Field(max_length=MAX_STYLED_TEXTS)]
PartsColors = Annotated[dict[Part, PartColors], Field(max_length=MAX_STYLED_TEXTS)]


class SlideLook(_Part):
    """The look of one slide; a part that is None is the template's own."""

    version: Literal[1] = LOOK_VERSION
    backdrop: Backdrop | None = None
    shade: Shade | None = None
    label: Label | None = None
    colors: Colors | None = None
    texts: dict[Language, TextStyles] = Field(default_factory=dict)
    words: dict[Language, WordStyles] = Field(default_factory=dict)
    moves: Moves = Field(default_factory=dict)
    """The parts away from where the template puts them, in every language."""

    parts: PartsColors = Field(default_factory=dict)
    """The items with an icon or a box of their own colour."""

    signature: Signature | None = None
    """Only read on the last slide."""

    @property
    def recolors(self) -> bool:
        """Whether a text may lie on, or have, a colour the template did not pick."""
        styled: list[TextStyle | WordStyle] = [
            *(style for each in self.texts.values() for style in each.values()),
            *(
                style
                for each in self.words.values()
                for styles in each.values()
                for style in styles
            ),
        ]
        return (
            self.backdrop is not None
            or self.shade is not None
            or self.label is not None
            or self.colors is not None
            or bool(self.parts)
            or any(style.color for style in styled)
        )

    @property
    def hides_picture(self) -> bool:
        """Whether a colour lies in the place of the picture, so none is needed."""
        return self.backdrop is not None and self.backdrop.source != "picture"

    @property
    def picture_file(self) -> str | None:
        """The file of the chosen picture; None when the slide shows its own."""
        if self.backdrop is None or self.hides_picture or not self.backdrop.picture:
            return None
        return chosen_file(self.backdrop.picture)

    @property
    def shown_credit(self) -> PhotoCredit | None:
        """The credit of the picture the slide shows; None when it needs none."""
        if self.picture_file is None or self.backdrop is None:
            return None
        return self.backdrop.credit

    def styles_of(self, language: str) -> Mapping[str, TextStyle]:
        """The styled texts of one language, by path."""
        return next((v for name, v in self.texts.items() if name == language), {})

    def words_of(self, language: str) -> Mapping[str, list[WordStyle]]:
        """The styled words of one language, by path."""
        return next((v for name, v in self.words.items() if name == language), {})


def chosen_file(picture: str) -> str:
    """Where a chosen picture is, from the folder of the carousel's files."""
    return f"{SHARED_IMAGES_DIR_NAME}/{CHOSEN_PICTURES_DIR}/{picture}"


def _without_empty(look: SlideLook) -> dict[str, object]:
    stored = look.model_dump(exclude_none=True)
    for field in ("texts", "words"):
        stored[field] = {
            language: kept
            for language, by_path in stored[field].items()
            if (kept := {path: style for path, style in by_path.items() if style})
        }
    stored["moves"] = {
        part: move for part, move in stored["moves"].items() if any(move.values())
    }
    stored["parts"] = {part: own for part, own in stored["parts"].items() if own}
    return {key: value for key, value in stored.items() if value != {}}


def clean_look(raw: object) -> dict[str, object] | None:
    """The look as it is stored, or None when it changes nothing or cannot be read."""
    if not isinstance(raw, Mapping) or not raw:
        return None
    try:
        look = SlideLook.model_validate(dict(raw))
    except ValidationError:
        return None
    stored = _without_empty(look)
    return stored if stored.keys() - {"version"} else None


def look_of(raw: object) -> SlideLook | None:
    """The look to draw, or None when the slide has none."""
    stored = clean_look(raw)
    return None if stored is None else SlideLook.model_validate(stored)


def hand_texts(raw: object, language: str) -> tuple[str, ...]:
    """The words a person put on the slide with its look: the label and who signs."""
    look = look_of(raw)
    if look is None:
        return ()
    label = look.label or Label()
    signed = look.signature or Signature()
    return label.en if language == "en" else label.pt, signed.name or ""


def picture_of(raw: object) -> str | None:
    """The name of the picture a look chose, shown now or not; None without one."""
    look = look_of(raw)
    return look.backdrop.picture if look and look.backdrop else None


def with_styling(
    record: dict[str, object], source: Mapping[str, object]
) -> dict[str, object]:
    """``record`` with the text sizes and the look of ``source``, when it has them."""
    look = clean_look(source.get(LOOK_KEY))
    styled = record if look is None else {**record, LOOK_KEY: look}
    return with_text_sizes(styled, source)


__all__ = [
    "AUTHOR_MAX_CHARS",
    "CHOSEN_PICTURES_DIR",
    "EARLIER_PICTURES_DIR",
    "LABEL_MAX_CHARS",
    "LOOK_KEY",
    "LOOK_VERSION",
    "STYLING_KEYS",
    "Backdrop",
    "Colors",
    "Label",
    "Move",
    "PartColors",
    "PhotoCredit",
    "Shade",
    "Signature",
    "SlideLook",
    "TextStyle",
    "WordStyle",
    "chosen_file",
    "clean_look",
    "hand_texts",
    "look_of",
    "picture_of",
    "with_styling",
]
