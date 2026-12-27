"""Composition root of the slide editor module."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import partial

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.protocols import ExportConfig
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.drafts import SlideDrafts
from rag_backend.modules.slide_editor.application.drawing import drawing_file
from rag_backend.modules.slide_editor.infrastructure.draft_rows import SqlDraftRows


def _now() -> datetime:
    return datetime.now(UTC)


def slide_drafts(session: AsyncSession, deck: EditorDeck) -> SlideDrafts:
    """The draft of the deck's carousel."""
    rows = SqlDraftRows(session, str(deck.project.id), _now)
    return SlideDrafts(rows, deck.current, _now)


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


__all__ = ["overflowing", "slide_drafts", "unreadable"]
