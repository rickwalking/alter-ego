"""Everything a design family draws with, in one place.

A family imports from here and from its own folder only.
"""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    ItemSizes,
    Look,
    Place,
    credit_place,
    drawing,
    label_slot,
    line,
    listed,
    picture_block,
    text_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    Draw,
    DrawnSlide,
    FamilySlide,
    Picture,
    Point,
    Quote,
    SlideFamily,
    SlideKind,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
    low_credit,
    source_strip,
)
from rag_backend.application.services.carousel_template.families.signing import (
    NOBODY,
    portrait,
    signed_line,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Face,
    Room,
    SetText,
    Type,
    fit,
    fit_in_one_of,
    line_width,
)

__all__ = [
    "NOBODY",
    "NO_CREDIT",
    "SLIDE_HEIGHT",
    "SLIDE_WIDTH",
    "Draw",
    "DrawnSlide",
    "Face",
    "FamilySlide",
    "ItemSizes",
    "Look",
    "Picture",
    "Place",
    "Point",
    "Quote",
    "Room",
    "SetText",
    "SlideFamily",
    "SlideKind",
    "Type",
    "credit_place",
    "drawing",
    "first_that_fits",
    "fit",
    "fit_in_one_of",
    "floor_of",
    "label_slot",
    "line",
    "line_width",
    "listed",
    "low_credit",
    "picture_block",
    "portrait",
    "signed_line",
    "source_strip",
    "text_block",
]
