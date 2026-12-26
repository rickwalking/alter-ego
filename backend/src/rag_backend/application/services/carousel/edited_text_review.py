"""An approval counts for the text it was given to.

The final approval of a company's carousel waits for the scores of its saved text. A
later change of that text is scored by no one, so it takes the approval back: the
carousel waits in its final review again, and the next approval scores the new text.
Sizes, the English text, personal carousels and decks without a rubric change nothing
here, as they are not scored either.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_switch_guard import (
    ReviewReopener,
    ReviewStateSource,
)
from rag_backend.application.services.carousel.final_review_scores import (
    Record,
    changes_scored_text,
)
from rag_backend.domain.constants.carousel_rubric import (
    LOG_EVENT_APPROVAL_WITHDRAWN,
)
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.modules.editorial.public import CarouselRubricAcl

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class TextChange:
    """The slides before and after an edit."""

    project_id: str
    before: Sequence[Record]
    after: Sequence[Record]


@dataclass(frozen=True)
class TextReview:
    """What an edit did to the scores and to the approval."""

    scores_dropped: bool = False
    approval_withdrawn: bool = False


@dataclass(frozen=True)
class EditedTextReview:
    """Drops the scores and the approval of a text that is being changed."""

    db: AsyncSession
    state: ReviewStateSource
    reopener: ReviewReopener

    async def follow(self, change: TextChange) -> TextReview:
        """Call before the new text is stored, in its transaction; only flushes.

        Raises ``ReopenRefusedError`` with nothing stored when the approval cannot be
        taken back: the carousel is already public, or its workflow has ended.
        """
        if not await changes_scored_text(
            self.db, change.project_id, (change.before, change.after)
        ):
            return TextReview()
        found = await self.state.review_state(change.project_id)
        approved = (
            found is not None
            and found.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
        )
        if approved:
            await self.reopener.reopen(change.project_id)
            logger.info(LOG_EVENT_APPROVAL_WITHDRAWN, project_id=change.project_id)
        await CarouselRubricAcl(self.db).clear_scores(change.project_id)
        return TextReview(scores_dropped=True, approval_withdrawn=approved)


__all__ = ["EditedTextReview", "TextChange", "TextReview"]
