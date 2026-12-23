"""The patterns that make a deck look generic, and how to fix each one."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

SLOP_PREFIX: Final[str] = "slop_"

SLOP_CLICHE: Final[str] = "slop_cliche"
SLOP_STOCK_PHRASE: Final[str] = "slop_stock_phrase"
SLOP_CONTRAST: Final[str] = "slop_contrast"
SLOP_TRIAD: Final[str] = "slop_triad"
SLOP_GENERIC_HEADING: Final[str] = "slop_generic_heading"
SLOP_OFF_TOPIC_HEADING: Final[str] = "slop_heading_off_topic"

COPY_FIXES: Final[Mapping[str, str]] = {
    SLOP_CLICHE: "This phrase is banned. State the concrete fact instead.",
    SLOP_STOCK_PHRASE: "Stock phrase. Delete it and say the specific thing.",
    SLOP_CONTRAST: "Drop the 'not just X, it is Y' construction. State Y directly.",
    SLOP_TRIAD: "Three one-word sentences for rhythm. Write one sentence that says "
    "something.",
    SLOP_GENERIC_HEADING: "This heading fits any topic. Name the subject of the slide.",
    SLOP_OFF_TOPIC_HEADING: "No word of the topic or the sources. Check that it says "
    "what the slide is about.",
}

SLOP_GRADIENT: Final[str] = "slop_gradient"
SLOP_ORB: Final[str] = "slop_gradient_orb"
SLOP_SHADOW: Final[str] = "slop_shadow"
SLOP_BLUR: Final[str] = "slop_blur"
SLOP_SIDE_BORDER: Final[str] = "slop_side_border"
SLOP_RADIUS: Final[str] = "slop_radius"
SLOP_COLOR: Final[str] = "slop_off_palette"
SLOP_TEXT_CARD: Final[str] = "slop_text_card"
SLOP_FONT: Final[str] = "slop_font"
SLOP_HEADING_COUNT: Final[str] = "slop_heading_count"
SLOP_HEADING_SCALE: Final[str] = "slop_heading_scale"
SLOP_MARGIN: Final[str] = "slop_margin"
SLOP_NO_OBJECT: Final[str] = "slop_no_object"
SLOP_FEW_LAYOUTS: Final[str] = "slop_few_layouts"
SLOP_REPEATED_LAYOUT: Final[str] = "slop_repeated_layout"

VISUAL_FIXES: Final[Mapping[str, str]] = {
    SLOP_GRADIENT: "Fill it with one palette color.",
    SLOP_ORB: "Remove the radial gradient.",
    SLOP_SHADOW: "Remove the shadow or glow.",
    SLOP_BLUR: "Remove the blur.",
    SLOP_SIDE_BORDER: "Remove the border on one side.",
    SLOP_RADIUS: "Use a corner radius of at most 10 px.",
    SLOP_COLOR: "Use a color of the profile's palette.",
    SLOP_TEXT_CARD: "Put the text on the ground, without a box around it.",
    SLOP_FONT: "Use the template's fonts.",
    SLOP_HEADING_COUNT: "Use exactly one heading per slide.",
    SLOP_HEADING_SCALE: "Make the heading at least twice the size of the body.",
    SLOP_MARGIN: "Keep the 84 px side margins and the footer line.",
    SLOP_NO_OBJECT: "Draw an object of the library on this slide.",
    SLOP_FEW_LAYOUTS: "Use at least three compositions in the deck.",
    SLOP_REPEATED_LAYOUT: "Change the composition; three in a row are equal.",
}

__all__ = [
    "COPY_FIXES",
    "SLOP_BLUR",
    "SLOP_CLICHE",
    "SLOP_COLOR",
    "SLOP_CONTRAST",
    "SLOP_FEW_LAYOUTS",
    "SLOP_FONT",
    "SLOP_GENERIC_HEADING",
    "SLOP_GRADIENT",
    "SLOP_HEADING_COUNT",
    "SLOP_HEADING_SCALE",
    "SLOP_MARGIN",
    "SLOP_NO_OBJECT",
    "SLOP_OFF_TOPIC_HEADING",
    "SLOP_ORB",
    "SLOP_PREFIX",
    "SLOP_RADIUS",
    "SLOP_REPEATED_LAYOUT",
    "SLOP_SHADOW",
    "SLOP_SIDE_BORDER",
    "SLOP_STOCK_PHRASE",
    "SLOP_TEXT_CARD",
    "SLOP_TRIAD",
    "VISUAL_FIXES",
]
