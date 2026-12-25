"""The saved covers the owner may put on slide 1 from Telegram. No I/O.

The review has one button that opens the choice; the choice shows a few covers as
numbered photos with a button each, and the way back to the library photo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.autopilot.domain.messages import (
    InlineButton,
    InlineKeyboard,
    callback_data,
)
from rag_backend.modules.autopilot.saved_cover_constants import (
    BUTTON_CHANGE_COVER,
    BUTTON_MY_PHOTO,
    CALLBACK_COVER_PICK_PREFIX,
    CALLBACK_COVER_SUFFIX,
    CALLBACK_COVERS_OPEN_PREFIX,
    CALLBACK_PHOTO_BACK_PREFIX,
    CALLBACK_SAVED_COVER_PATTERN,
    COVER_NAME_CHARS,
    KIND_COVER_PICK,
    SAVED_COVERS_SHOWN,
)

_CALLBACK = re.compile(CALLBACK_SAVED_COVER_PATTERN)


@dataclass(frozen=True, kw_only=True)
class SavedCoverFile:
    """One cover and its stored picture."""

    asset_id: UUID
    path: str


@dataclass(frozen=True, kw_only=True)
class SavedCoverMenu:
    """What slide 1 may show instead: covers, least used first, or the photo."""

    covers: tuple[SavedCoverFile, ...] = ()
    photo_back: bool = False

    @property
    def is_empty(self) -> bool:
        """Whether there is nothing to change slide 1 to."""
        return not self.covers and not self.photo_back

    @property
    def shown(self) -> tuple[SavedCoverFile, ...]:
        """The covers one message shows."""
        return self.covers[:SAVED_COVERS_SHOWN]

    def named(self, token: str) -> SavedCoverFile | None:
        """The one cover a button names; None when it is not offered any more."""
        found = [cover for cover in self.covers if cover_token(cover) == token]
        return found[0] if len(found) == 1 else None


class SavedCoverShelf(Protocol):
    """The saved covers of a carousel's own company."""

    async def menu(self, project_id: str) -> SavedCoverMenu:
        """What the carousel may change to; empty for one without a photo cover."""
        ...

    async def slide_cover(self, project_id: str, asset_id: UUID) -> SlideCover | None:
        """The cover for slide 1; None when the carousel may not use it."""
        ...


@dataclass(frozen=True, kw_only=True)
class SavedCoverCallback:
    """One tap: its kind, the run, and the cover it names."""

    kind: str
    run_id: UUID
    token: str = ""


def cover_token(cover: SavedCoverFile) -> str:
    """The short name of a cover in a button."""
    return cover.asset_id.hex[:COVER_NAME_CHARS]


def parse_saved_cover_callback(data: str) -> SavedCoverCallback | None:
    """One of the three buttons; None for anything else.

    Only a pick names a cover, and it always does.
    """
    match = _CALLBACK.fullmatch(data)
    if match is None:
        return None
    kind, run_id, token = match.group(1), match.group(2), match.group(3) or ""
    if bool(token) != (kind == KIND_COVER_PICK):
        return None
    return SavedCoverCallback(kind=kind, run_id=UUID(run_id), token=token)


def with_saved_covers_row(
    keyboard: InlineKeyboard, run_id: UUID, *, offered: bool
) -> InlineKeyboard:
    """``keyboard`` plus the button that opens the choice, on its own last row."""
    if not offered:
        return keyboard
    button = InlineButton(
        text=BUTTON_CHANGE_COVER,
        callback_data=callback_data(CALLBACK_COVERS_OPEN_PREFIX, run_id),
    )
    return InlineKeyboard(rows=(*keyboard.rows, (button,)))


def saved_cover_keyboard(run_id: UUID, menu: SavedCoverMenu) -> InlineKeyboard:
    """A numbered button for each cover shown, then the library photo."""
    pick = callback_data(CALLBACK_COVER_PICK_PREFIX, run_id)
    numbers = tuple(
        InlineButton(
            text=str(number),
            callback_data=pick + CALLBACK_COVER_SUFFIX.format(cover=cover_token(cover)),
        )
        for number, cover in enumerate(menu.shown, start=1)
    )
    photo = InlineButton(
        text=BUTTON_MY_PHOTO,
        callback_data=callback_data(CALLBACK_PHOTO_BACK_PREFIX, run_id),
    )
    rows = ((numbers,) if numbers else ()) + (((photo,),) if menu.photo_back else ())
    return InlineKeyboard(rows=rows)


__all__ = [
    "SavedCoverCallback",
    "SavedCoverFile",
    "SavedCoverMenu",
    "SavedCoverShelf",
    "cover_token",
    "parse_saved_cover_callback",
    "saved_cover_keyboard",
    "with_saved_covers_row",
]
