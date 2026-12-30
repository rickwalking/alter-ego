"""What the review says about a found cover, and its buttons. No I/O."""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

from rag_backend.domain.constants.slide_cover import (
    COVER_KIND_DESIGNED,
    COVER_KIND_PHOTO,
    COVER_KIND_SCREENSHOT,
)
from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.autopilot.domain.found_cover_state import CoverChoice
from rag_backend.modules.autopilot.domain.messages import (
    InlineButton,
    InlineKeyboard,
    callback_data,
)
from rag_backend.modules.autopilot.found_cover_constants import (
    BUTTON_DESIGNED,
    BUTTON_OTHER_PHOTO,
    BUTTON_OWN_PHOTO,
    BUTTON_SOME_PHOTO,
    CALLBACK_DESIGNED_PREFIX,
    CALLBACK_FOUND_PATTERN,
    CALLBACK_OWN_PREFIX,
    CALLBACK_PHOTO_PREFIX,
    KIND_FOUND_DESIGNED,
    KIND_FOUND_OWN,
    KIND_FOUND_PHOTO,
    TEXT_COVER_CHOSEN,
    TEXT_COVER_DESIGNED,
    TEXT_COVER_PHOTO,
    TEXT_COVER_SCREENSHOT,
    TEXT_LICENCE_NOTE,
    TEXT_RIGHTS_NOTE,
)

_CALLBACK = re.compile(CALLBACK_FOUND_PATTERN)
_CHOICES = {
    KIND_FOUND_PHOTO: CoverChoice.PHOTO,
    KIND_FOUND_DESIGNED: CoverChoice.DESIGNED,
    KIND_FOUND_OWN: CoverChoice.OWN,
}
_BETWEEN = "\n\n"


@dataclass(frozen=True, kw_only=True)
class FoundCoverOffer:
    """What slide 1 shows, whose it is, and what may replace it."""

    kind: str
    photo: PhotoCredit | None
    source: str
    other_photo: bool
    own_photo: bool
    for_company: bool = False


@dataclass(frozen=True, kw_only=True)
class FoundCoverTap:
    """One tap: what the owner wants on slide 1 of which run."""

    choice: CoverChoice
    run_id: UUID


def parse_found_cover_tap(data: str) -> FoundCoverTap | None:
    """One of the three buttons; None for anything else."""
    match = _CALLBACK.fullmatch(data)
    if match is None:
        return None
    return FoundCoverTap(choice=_CHOICES[match[1]], run_id=UUID(match[2]))


def is_offered(offer: FoundCoverOffer, choice: CoverChoice) -> bool:
    """Whether the review has a button for ``choice`` now."""
    if choice is CoverChoice.PHOTO:
        return offer.other_photo
    if choice is CoverChoice.OWN:
        return offer.own_photo
    return offer.kind != COVER_KIND_DESIGNED


def with_found_cover_rows(
    keyboard: InlineKeyboard, run_id: UUID, offer: FoundCoverOffer | None
) -> InlineKeyboard:
    """``keyboard`` plus the covers slide 1 may change to (no offer: unchanged)."""
    if offer is None:
        return keyboard
    photo = BUTTON_OTHER_PHOTO if offer.kind == COVER_KIND_PHOTO else BUTTON_SOME_PHOTO
    buttons = (
        (CoverChoice.PHOTO, photo, CALLBACK_PHOTO_PREFIX),
        (CoverChoice.DESIGNED, BUTTON_DESIGNED, CALLBACK_DESIGNED_PREFIX),
        (CoverChoice.OWN, BUTTON_OWN_PHOTO, CALLBACK_OWN_PREFIX),
    )
    rows = tuple(
        (InlineButton(text=text, callback_data=callback_data(prefix, run_id)),)
        for choice, text, prefix in buttons
        if is_offered(offer, choice)
    )
    return InlineKeyboard(rows=(*keyboard.rows, *rows))


def with_found_cover(text: str, offer: FoundCoverOffer | None) -> str:
    """The review text plus whose picture slide 1 is and what approving it means."""
    if offer is None:
        return text
    return f"{text}{_BETWEEN}{_said(offer)}"


def _said(offer: FoundCoverOffer) -> str:
    if offer.kind == COVER_KIND_DESIGNED:
        return TEXT_COVER_DESIGNED
    if offer.photo is not None:
        credit = TEXT_COVER_PHOTO.format(
            author=offer.photo.author,
            licence=offer.photo.licence,
            page=offer.photo.page,
        )
        note = TEXT_RIGHTS_NOTE if offer.for_company else TEXT_LICENCE_NOTE
        return f"{credit}\n{note}"
    if offer.kind == COVER_KIND_SCREENSHOT:
        said = TEXT_COVER_SCREENSHOT.format(credit=offer.source)
        return f"{said}\n{TEXT_RIGHTS_NOTE}" if offer.for_company else said
    return TEXT_COVER_CHOSEN


__all__ = [
    "FoundCoverOffer",
    "FoundCoverTap",
    "is_offered",
    "parse_found_cover_tap",
    "with_found_cover",
    "with_found_cover_rows",
]
