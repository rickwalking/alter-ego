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
from rag_backend.application.services.carousel_template.families.brand import (
    BLACK,
    WHITE,
    Brand,
    Rule,
    are_alike,
    away_from,
    darker,
    lighter,
    most_like,
    moved,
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
    notice_strip,
    source_strip,
)
from rag_backend.application.services.carousel_template.families.number_row import (
    NumberRow,
)
from rag_backend.application.services.carousel_template.families.signing import (
    NOBODY,
    logo,
    portrait,
    signed_line,
    signed_up,
)
from rag_backend.application.services.carousel_template.families.spoken import (
    bold_parts,
    plain_text,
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
from rag_backend.application.services.carousel_template.readable_color import (
    READABLE,
    READABLE_LARGE,
    contrast_of,
    mixed,
)

__all__ = [
    "BLACK",
    "NOBODY",
    "NO_CREDIT",
    "READABLE",
    "READABLE_LARGE",
    "SLIDE_HEIGHT",
    "SLIDE_WIDTH",
    "WHITE",
    "Brand",
    "Draw",
    "DrawnSlide",
    "Face",
    "FamilySlide",
    "ItemSizes",
    "Look",
    "NumberRow",
    "Picture",
    "Place",
    "Point",
    "Quote",
    "Room",
    "Rule",
    "SetText",
    "SlideFamily",
    "SlideKind",
    "Type",
    "are_alike",
    "away_from",
    "bold_parts",
    "contrast_of",
    "credit_place",
    "darker",
    "drawing",
    "first_that_fits",
    "fit",
    "fit_in_one_of",
    "floor_of",
    "label_slot",
    "lighter",
    "line",
    "line_width",
    "listed",
    "logo",
    "low_credit",
    "mixed",
    "most_like",
    "moved",
    "notice_strip",
    "picture_block",
    "plain_text",
    "portrait",
    "signed_line",
    "signed_up",
    "source_strip",
    "text_block",
]
