"""Keep the draft of a carousel's slides, one save at a time.

A save names the draft it started from. When someone saved in between, or the
carousel's own slides changed, nothing is written and the caller is told.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol

from rag_backend.domain.citations import SOURCE_LINE_KEY
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.modules.slide_editor.application.labels import (
    filled_labels,
)
from rag_backend.modules.slide_editor.constants import (
    MAX_VERSIONS,
    SAME_VERSION_WINDOW,
    VersionKind,
)
from rag_backend.modules.slide_editor.domain.models import (
    DraftChangedError,
    DraftToken,
    DraftVersion,
    SlideWork,
    StoredDraft,
)

_OFFERED_LINES = (CLOSING_LINE_KEY, SOURCE_LINE_KEY)


@dataclass(frozen=True)
class DraftWrite:
    """What one save stores; no slides once the carousel is finished."""

    based_on: str
    slides: tuple[SlideWork, ...] | None
    user_id: str


@dataclass(frozen=True)
class VersionWrite:
    """One version to keep; ``number`` replaces the version of that number."""

    kind: VersionKind
    draft: DraftWrite
    number: int
    started_at: datetime


class DraftRows(Protocol):
    """The stored draft and versions of one carousel."""

    async def read(self) -> StoredDraft | None:
        """The draft, or None before the first save."""
        ...

    async def write(self, expected: int, draft: DraftWrite) -> bool:
        """Store the draft when its revision is still ``expected``."""
        ...

    async def newest(self) -> DraftVersion | None:
        """The last kept version."""
        ...

    async def versions(self) -> list[DraftVersion]:
        """Every kept version, newest first."""
        ...

    async def keep(self, version: VersionWrite) -> None:
        """Store or replace a version."""
        ...

    async def drop_older_than(self, number: int) -> None:
        """Forget the versions before ``number``."""
        ...


@dataclass(frozen=True)
class CurrentSlides:
    """The carousel's own slides, and the name of exactly these texts."""

    slides: tuple[SlideWork, ...]
    based_on: str

    def settled(self, slides: Sequence[SlideWork]) -> tuple[SlideWork, ...]:
        """``slides``, where one changed back is as approved as the carousel's own.

        Work kept before slides had lists has the carousel's own points and labels, and
        work kept before the closing line or the source could change has the carousel's.
        """
        own = {slide.index: slide for slide in self.slides}
        settled = []
        for slide in slides:
            known = own.get(slide.index)
            if known and slide.lists is None:
                texts = filled_labels(slide.texts, known.texts)
                slide = replace(slide, texts=texts, lists=known.lists)
            if known:
                slide = _with_missing_lines(slide, known)
            if known and known.approved and slide.same_content(known):
                slide = replace(slide, approved=True)
            settled.append(slide)
        return tuple(settled)


def _with_missing_lines(slide: SlideWork, known: SlideWork) -> SlideWork:
    """``slide`` with the closing line and the source of ``known`` where it has none."""
    texts = {
        language: {
            **{
                key: line
                for key in _OFFERED_LINES
                if own and (line := known.texts.get(language, {}).get(key))
            },
            **own,
        }
        for language, own in slide.texts.items()
    }
    return replace(slide, texts=texts)


@dataclass(frozen=True)
class OpenDraft:
    """The slides to edit now."""

    token: DraftToken
    slides: tuple[SlideWork, ...]
    saved_at: datetime | None = None


@dataclass(frozen=True)
class SlideDrafts:
    """The draft of one carousel, against the slides it has now."""

    rows: DraftRows
    current: CurrentSlides
    now: Callable[[], datetime]

    async def open(self) -> OpenDraft:
        """The saved work, or the carousel's own slides when there is none.

        A draft of slides that were rewritten since is not offered again; its text stays
        in the versions.
        """
        stored = await self.rows.read()
        revision = stored.token.revision if stored else 0
        token = DraftToken(revision, self.current.based_on)
        if stored is None or stored.slides is None or stored.token != token:
            return OpenDraft(token, self.current.slides)
        return OpenDraft(token, self.current.settled(stored.slides), stored.saved_at)

    async def save(
        self, seen: DraftToken, slides: Sequence[SlideWork], user_id: str
    ) -> OpenDraft:
        """Store ``slides`` and keep a version of them."""
        saved_at, settled = self.now(), self.current.settled(slides)
        draft = DraftWrite(self.current.based_on, settled, user_id)
        await self._write(seen, draft)
        await self._keep_edit(draft)
        token = DraftToken(seen.revision + 1, self.current.based_on)
        return OpenDraft(token, settled, saved_at)

    async def finish(
        self, seen: DraftToken, slides: Sequence[SlideWork], user_id: str
    ) -> None:
        """Close the draft: its slides become the carousel's own."""
        await self._write(seen, DraftWrite(self.current.based_on, None, user_id))
        kept = DraftWrite(self.current.based_on, tuple(slides), user_id)
        newest = await self.rows.newest()
        number = newest.number + 1 if newest else 1
        await self._keep(VersionWrite(VersionKind.FINISH, kept, number, self.now()))

    async def hand_over(self, seen: DraftToken, user_id: str) -> None:
        """Close the draft whose slides a running step takes along.

        They come back as the carousel's own; until then the versions keep them.
        """
        await self._write(seen, DraftWrite(self.current.based_on, None, user_id))

    async def _write(self, seen: DraftToken, draft: DraftWrite) -> None:
        if seen.based_on != self.current.based_on:
            raise DraftChangedError
        if not await self.rows.write(seen.revision, draft):
            raise DraftChangedError

    async def _keep_edit(self, draft: DraftWrite) -> None:
        """One version per person and few minutes, after the slides it began with."""
        newest, now = await self.rows.newest(), self.now()
        number, started_at = (newest.number if newest else 0) + 1, now
        if newest is None or newest.based_on != draft.based_on:
            own = DraftWrite(draft.based_on, self.current.slides, draft.user_id)
            await self._keep(VersionWrite(VersionKind.START, own, number, now))
            number += 1
        elif (
            newest.kind is VersionKind.EDIT
            and newest.saved_by == draft.user_id
            and now - newest.started_at < SAME_VERSION_WINDOW
        ):
            number, started_at = newest.number, newest.started_at
        await self._keep(VersionWrite(VersionKind.EDIT, draft, number, started_at))

    async def _keep(self, version: VersionWrite) -> None:
        await self.rows.keep(version)
        await self.rows.drop_older_than(version.number - MAX_VERSIONS + 1)


__all__ = [
    "CurrentSlides",
    "DraftRows",
    "DraftWrite",
    "OpenDraft",
    "SlideDrafts",
    "VersionWrite",
]
