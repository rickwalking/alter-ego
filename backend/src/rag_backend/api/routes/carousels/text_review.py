"""A text edit that takes an approval back: its wiring and its answers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
    checkpoint_reopener,
)
from rag_backend.application.services.carousel.cover_switch_guard import (
    ReopenRefusedError,
)
from rag_backend.application.services.carousel.edited_text_review import (
    EditedTextReview,
)
from rag_backend.modules.autopilot import cover_review_hold
from rag_backend.modules.editorial.public import ApprovalReopen, EditorialReviewState


def edited_text_review(request: Request, session: AsyncSession) -> EditedTextReview:
    """The review of edited texts, on this app's checkpoints."""
    return EditedTextReview(
        db=session,
        state=EditorialReviewState(session),
        reopener=ApprovalReopen(session, checkpoint_reopener(request)),
    )


@contextmanager
def approval_kept_refusals() -> Iterator[None]:
    """Answer 409 when the text changed but its approval cannot be taken back."""
    try:
        yield
    except ReopenRefusedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=exc.reason) from exc


async def announce_withdrawal(project_id: str, *, withdrawn: bool) -> None:
    """Give the autopilot run of a carousel that lost its approval a new review."""
    if withdrawn:
        await cover_review_hold().reopened(project_id)


__all__ = ["announce_withdrawal", "approval_kept_refusals", "edited_text_review"]
