"""Take a wish for the picture of one slide, and carry it out in the background.

Nothing changes on the slide: the finished picture is kept beside the others of the
carousel, and a person puts it on the slide with an ordinary edit.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

import structlog

from rag_backend.modules.slide_editor.constants import (
    CODE_NO_PICTURES_LEFT,
    CODE_PICTURE_UNDER_WAY,
    CODE_TOO_MANY_PICTURES,
    OPEN_PICTURES_PER_CAROUSEL,
    PICTURE_ATTEMPTS_PER_CAROUSEL,
    PICTURE_BEAT_SECONDS,
    PICTURE_SILENCE,
    PICTURE_TOTAL_SECONDS,
    PICTURES_PER_CAROUSEL,
    PROBLEM_INTERRUPTED,
    PROBLEM_NOT_DRAWN,
    PROBLEM_NOT_OURS,
    PROBLEM_NOT_READ,
    PictureMode,
    RequestState,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.picture_request import (
    PictureRequest,
    PictureStep,
    SlideWish,
    WishReading,
)

logger = structlog.get_logger(__name__)

_LOG_NOT_READ = "slide_picture_wish_not_read"
_LOG_NOT_DRAWN = "slide_picture_not_drawn"
_LOG_NO_BEAT = "slide_picture_beat_not_stored"
_LOG_DONE = "slide_picture_ready"


class PictureRequestRows(Protocol):
    """The requests of one carousel. A step only changes a request that is open."""

    async def all(self) -> list[PictureRequest]: ...

    async def add(self, request: PictureRequest) -> None: ...

    async def step(self, request_id: UUID, step: PictureStep) -> bool: ...

    async def lose_silent(self, before: datetime, lost: PictureStep) -> None: ...


class PictureLog(Protocol):
    """The same, for the one who draws: each call is stored at once."""

    async def step(self, request_id: UUID, step: PictureStep) -> bool: ...

    async def beat(self, request_id: UUID) -> None: ...


class SlideDesigner(Protocol):
    """Whoever reads the wish and draws the picture."""

    async def read(self, wish: SlideWish) -> WishReading: ...

    async def draw(self, request: PictureRequest) -> str:
        """The name of the new picture, kept for the slides of the carousel."""
        ...


@dataclass(frozen=True)
class SlidePictures:
    """The requests of one carousel, as a person sees and makes them."""

    rows: PictureRequestRows
    now: Callable[[], datetime]

    async def known(self) -> list[PictureRequest]:
        """All requests, the newest first; one lost with its server has failed."""
        lost = PictureStep(state=RequestState.FAILED, problem=PROBLEM_INTERRUPTED)
        await self.rows.lose_silent(self.now() - PICTURE_SILENCE, lost)
        return await self.rows.all()

    async def ask(self, request: PictureRequest) -> None:
        """Take the request, unless its slide waits for one or too many were made."""
        known = await self.known()
        waiting = [each for each in known if each.open]
        if any(each.slide_index == request.slide_index for each in waiting):
            raise EditorRefusalError(CODE_PICTURE_UNDER_WAY, request.slide_index)
        if len(waiting) >= OPEN_PICTURES_PER_CAROUSEL:
            raise EditorRefusalError(CODE_TOO_MANY_PICTURES)
        if pictures_left(known) == 0:
            raise EditorRefusalError(CODE_NO_PICTURES_LEFT)
        await self.rows.add(request)


def pictures_left(known: Sequence[PictureRequest]) -> int:
    """How many more pictures the carousel gets; one under way takes its place."""
    if len(known) >= PICTURE_ATTEMPTS_PER_CAROUSEL:
        return 0
    taken = sum(each.open or each.state is RequestState.READY for each in known)
    return max(0, PICTURES_PER_CAROUSEL - taken)


def newest_by_slide(known: Sequence[PictureRequest]) -> list[PictureRequest]:
    """The newest request of each slide, in the order of the slides."""
    newest: dict[int, PictureRequest] = {}
    for each in known:
        newest.setdefault(each.slide_index, each)
    return [newest[index] for index in sorted(newest)]


@dataclass(frozen=True)
class PictureRun:
    """One request carried out: read, drawn and kept."""

    request: PictureRequest
    wish: SlideWish
    designer: SlideDesigner
    log: PictureLog

    async def run(self) -> None:
        """Carry it out, with a sign of life while it lasts."""
        beating = asyncio.create_task(self._beat())
        try:
            async with asyncio.timeout(PICTURE_TOTAL_SECONDS):
                await self._carry_out()
        except TimeoutError:
            await self._fail(PROBLEM_NOT_DRAWN)
        finally:
            beating.cancel()

    async def _beat(self) -> None:
        """One sign of life that cannot be stored must not end the others."""
        while True:
            await asyncio.sleep(PICTURE_BEAT_SECONDS)
            try:
                await self.log.beat(self.request.id)
            except Exception as exc:
                logger.warning(_LOG_NO_BEAT, error=type(exc).__name__)

    async def _carry_out(self) -> None:
        try:
            reading = await self.designer.read(self.wish)
        except Exception as exc:
            logger.warning(_LOG_NOT_READ, error=type(exc).__name__)
            await self._fail(PROBLEM_NOT_READ)
            return
        asked_back = _asked_back(reading, self.wish)
        if asked_back is not None:
            await self.log.step(self.request.id, asked_back)
            return
        scene = reading.scene
        drawing = PictureStep(
            state=RequestState.DRAWING, mode=reading.mode, scene=scene
        )
        if await self.log.step(self.request.id, drawing):
            await self._draw(reading)

    async def _draw(self, reading: WishReading) -> None:
        asked = replace(self.request, mode=reading.mode, scene=reading.scene)
        try:
            picture = await self.designer.draw(asked)
        except TimeoutError:
            raise
        except Exception as exc:
            logger.warning(_LOG_NOT_DRAWN, error=type(exc).__name__, exc_info=True)
            await self._fail(PROBLEM_NOT_DRAWN)
            return
        ready = PictureStep(
            state=RequestState.READY,
            picture=picture,
            said=reading.said,
            scene=self._shown_now(reading),
        )
        await self.log.step(self.request.id, ready)
        logger.info(_LOG_DONE, mode=reading.mode, slide=self.request.slide_index)

    def _shown_now(self, reading: WishReading) -> str:
        """What the picture shows: a changed one still shows the rest of its scene."""
        if reading.mode is PictureMode.EDIT and self.wish.shows:
            return f"{self.wish.shows}. {reading.scene}"
        return reading.scene

    async def _fail(self, problem: str) -> None:
        failed = PictureStep(state=RequestState.FAILED, problem=problem)
        await self.log.step(self.request.id, failed)


def _asked_back(reading: WishReading, wish: SlideWish) -> PictureStep | None:
    """The question to the person; None when the picture can be drawn."""
    if reading.mode is PictureMode.EDIT and not wish.can_change:
        return PictureStep(state=RequestState.QUESTION, problem=PROBLEM_NOT_OURS)
    if reading.mode is None or not reading.scene:
        return PictureStep(state=RequestState.QUESTION, said=reading.said)
    return None


__all__ = [
    "PictureLog",
    "PictureRequestRows",
    "PictureRun",
    "SlideDesigner",
    "SlidePictures",
    "newest_by_slide",
    "pictures_left",
]
