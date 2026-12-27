"""Composition root of the slide editor module."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from functools import partial

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.protocols import ExportConfig
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.drafts import SlideDrafts
from rag_backend.modules.slide_editor.application.drawing import drawing_file
from rag_backend.modules.slide_editor.application.picture_requests import (
    PictureLog,
    PictureRun,
    SlidePictures,
)
from rag_backend.modules.slide_editor.infrastructure.draft_rows import SqlDraftRows
from rag_backend.modules.slide_editor.infrastructure.picture_rows import (
    SqlPictureLog,
    SqlPictureRows,
)

logger = structlog.get_logger(__name__)

_LOG_LOST = "slide_picture_run_lost"
_drawing: set[asyncio.Task[None]] = set()


def _now() -> datetime:
    return datetime.now(UTC)


def slide_drafts(session: AsyncSession, deck: EditorDeck) -> SlideDrafts:
    """The draft of the deck's carousel."""
    rows = SqlDraftRows(session, str(deck.project.id), _now)
    return SlideDrafts(rows, deck.current, _now)


def slide_pictures(session: AsyncSession, project_id: str) -> SlidePictures:
    """The pictures people asked for on the slides of one carousel."""
    return SlidePictures(SqlPictureRows(session, project_id, _now), _now)


def picture_log() -> PictureLog:
    """What a run writes down, on sessions of its own."""
    from rag_backend.infrastructure.database.config import get_session_maker

    return SqlPictureLog(get_session_maker(), _now)


def _ended(task: asyncio.Task[None]) -> None:
    _drawing.discard(task)
    if not task.cancelled() and (lost := task.exception()) is not None:
        logger.error(_LOG_LOST, error=type(lost).__name__)


def start_picture(run: PictureRun) -> asyncio.Task[None]:
    """Carry ``run`` out while the request that asked for it already answers.

    It is lost with the server; the request is then ended when it is next read.
    """
    task = asyncio.create_task(run.run())
    _drawing.add(task)
    task.add_done_callback(_ended)
    return task


def _export_config(deck: EditorDeck) -> ExportConfig:
    project = deck.project
    return ExportConfig(
        policy_version=project.presentation_policy_version,
        slide_count=len(deck.records),
        template=carousel_profile(project).visual.template,
    )


async def unreadable(
    deck: EditorDeck, page: str, slides: frozenset[int]
) -> frozenset[int]:
    """The ones of ``slides`` with a text too close to what lies behind it."""
    from rag_backend.infrastructure.external.playwright_unreadable_text import (
        StyledPage,
        unreadable_slides,
    )

    return await unreadable_slides(
        StyledPage(page, slides, _export_config(deck)),
        partial(drawing_file, deck.project),
    )


async def overflowing(deck: EditorDeck, page: str) -> frozenset[int]:
    """The slides of ``page`` the export would refuse for the room their text takes."""
    from rag_backend.infrastructure.external.playwright_export import (
        overflowing_slides,
    )

    return await overflowing_slides(
        page, _export_config(deck), partial(drawing_file, deck.project)
    )


__all__ = [
    "overflowing",
    "picture_log",
    "slide_drafts",
    "slide_pictures",
    "start_picture",
    "unreadable",
]
