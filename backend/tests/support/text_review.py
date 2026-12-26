"""The review of edited texts, on a session and a checkpoint that stands still."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.edited_text_review import (
    EditedTextReview,
)
from rag_backend.modules.editorial.public import (
    ApprovalReopen,
    CheckpointReopener,
    EditorialReviewState,
)


class StillCheckpoint:
    """Counts what is asked to wait for a review again, and says whether it can."""

    def __init__(self, *, reopens: bool = True) -> None:
        self.reopens = reopens
        self.asked: list[str] = []

    async def reopen(self, project_id: str) -> bool:
        """Whether the carousel waits for its final review again."""
        self.asked.append(project_id)
        return self.reopens


def text_review(
    session: AsyncSession, checkpoint: CheckpointReopener | None = None
) -> EditedTextReview:
    """What a slide edit asks before it stores a text."""
    return EditedTextReview(
        db=session,
        state=EditorialReviewState(session),
        reopener=ApprovalReopen(session, checkpoint or StillCheckpoint()),
    )


__all__ = ["StillCheckpoint", "text_review"]
