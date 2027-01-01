"""The families a person can choose for a text, as Google Fonts serves them.

Only the weights and the slant a family really has are listed: a browser would imitate
the others, and the file would not look like the family.
"""

from __future__ import annotations

from typing import Literal, NamedTuple, get_args
from urllib.parse import quote_plus

FONT_STYLES_URL = "https://fonts.googleapis.com/css2"

CODE_FONTS_UNREACHABLE = "fonts_unreachable"

FamilyName = Literal[
    "Inter",
    "Montserrat",
    "DM Sans",
    "Archivo",
    "Space Grotesk",
    "Anton",
    "Unbounded",
    "Oswald",
    "Playfair Display",
    "Lora",
    "JetBrains Mono",
    "Caveat",
    "Knewave",
    "Baloo 2",
    "Big Shoulders Display",
    "Familjen Grotesk",
    "League Gothic",
    "Cabin",
    "Fraunces",
    "Atkinson Hyperlegible",
    "Lilita One",
    "Barlow",
    "Gochi Hand",
    "Titan One",
    "Six Caps",
    "Hanken Grotesk",
]


class FontFamily(NamedTuple):
    """``width`` is how wide it runs at most, against the companies' own font.

    Measured in a browser over Portuguese titles and notes, at both of its weights.
    ``optical`` is the range of type sizes it has letters for, and ``steps`` tells that
    it has its lightest and heaviest weight and none between them.
    """

    lightest: int
    heaviest: int
    italic: bool
    width: float
    optical: str = ""
    steps: bool = False


FAMILIES: dict[FamilyName, FontFamily] = {
    "Inter": FontFamily(100, 900, italic=True, width=1.13),
    "Montserrat": FontFamily(100, 900, italic=True, width=1.21),
    "DM Sans": FontFamily(100, 900, italic=True, width=1.11),
    "Archivo": FontFamily(100, 900, italic=True, width=1.15),
    "Space Grotesk": FontFamily(300, 700, italic=False, width=1.11),
    "Anton": FontFamily(400, 400, italic=False, width=0.94),
    "Unbounded": FontFamily(200, 900, italic=False, width=1.45),
    "Oswald": FontFamily(200, 700, italic=False, width=0.92),
    "Playfair Display": FontFamily(400, 900, italic=True, width=1.12),
    "Lora": FontFamily(400, 700, italic=True, width=1.1),
    "JetBrains Mono": FontFamily(100, 800, italic=True, width=1.37),
    "Caveat": FontFamily(400, 700, italic=False, width=0.81),
    "Knewave": FontFamily(400, 400, italic=False, width=1.07),
    "Baloo 2": FontFamily(400, 800, italic=False, width=1.05),
    "Big Shoulders Display": FontFamily(100, 900, italic=False, width=0.82),
    "Familjen Grotesk": FontFamily(400, 700, italic=True, width=1.05),
    "League Gothic": FontFamily(400, 400, italic=False, width=0.63),
    "Cabin": FontFamily(400, 700, italic=True, width=1.0),
    "Fraunces": FontFamily(100, 900, italic=True, width=1.13, optical="9..144"),
    "Atkinson Hyperlegible": FontFamily(400, 700, italic=True, width=1.14, steps=True),
    "Lilita One": FontFamily(400, 400, italic=False, width=1.03),
    "Barlow": FontFamily(500, 700, italic=True, width=1.07, steps=True),
    "Gochi Hand": FontFamily(400, 400, italic=False, width=1.03),
    "Titan One": FontFamily(400, 400, italic=False, width=1.27),
    "Six Caps": FontFamily(400, 400, italic=False, width=0.47),
    "Hanken Grotesk": FontFamily(100, 900, italic=True, width=1.08),
}
FAMILY_NAMES: tuple[FamilyName, ...] = get_args(FamilyName)


class FontsUnreachableError(RuntimeError):
    """A chosen font did not come; drawn in another one the file would be wrong."""

    def __init__(self) -> None:
        super().__init__(CODE_FONTS_UNREACHABLE)


def _axes(family: FontFamily) -> str:
    """The slants, type sizes and weights to ask for, in the order the address needs."""
    if family.lightest == family.heaviest:
        return ""
    weights = [f"{family.lightest}..{family.heaviest}"]
    if family.steps:
        weights = [str(family.lightest), str(family.heaviest)]
    names, drawn = "wght", weights
    if family.optical:
        names, drawn = "opsz,wght", [f"{family.optical},{each}" for each in weights]
    if family.italic:
        names = f"ital,{names}"
        drawn = [f"{slant},{each}" for slant in (0, 1) for each in drawn]
    return f":{names}@{';'.join(drawn)}"


def font_address(name: FamilyName) -> str:
    """The stylesheet that loads one family; until it is there, no text is shown."""
    family = f"{quote_plus(name)}{_axes(FAMILIES[name])}"
    return f"{FONT_STYLES_URL}?family={family}&display=block"


__all__ = [
    "CODE_FONTS_UNREACHABLE",
    "FAMILIES",
    "FAMILY_NAMES",
    "FONT_STYLES_URL",
    "FamilyName",
    "FontFamily",
    "FontsUnreachableError",
    "font_address",
]
