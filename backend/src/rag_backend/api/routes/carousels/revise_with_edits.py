"""A wish about the texts takes along what the person changed by hand."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowResumeRequest
from rag_backend.domain.constants.carousel_workflow import (
    REVIEW_ACTION_REVISE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.modules.slide_editor.public import (
    EditorStage,
    StateReader,
    open_edits,
)


async def edits_taken_along(
    db: AsyncSession,
    workflow: StateReader,
    wish: tuple[str, EditorialWorkflowResumeRequest],
) -> dict[str, object]:
    """The slides saved in the editor, as the worker applies them before the wish.

    ``wish`` is the carousel and what was sent. Without this the writer would change the
    texts from before those edits, and the edits would be gone. Slides sent along with
    the request are the newer ones, so the draft is not read then.
    """
    project_id, body = wish
    sent = body.structured_feedback
    if body.action != REVIEW_ACTION_REVISE or (sent and sent.edited_localized_slides):
        return {}
    edits = await open_edits(db, workflow, (project_id, {EditorStage.REVIEW}))
    return {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: edits} if edits else {}


__all__ = ["edits_taken_along"]
