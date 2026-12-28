"""Whether someone's changes in the slide editor hold the autopilot."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.editorial.public import EditorialWorkflowEngine
from rag_backend.modules.slide_editor.public import EditorStage, has_open_edits


async def has_unapplied_edit(
    session: AsyncSession, engine: EditorialWorkflowEngine, project_id: str
) -> bool:
    """Whether an edit waits for the approval of the pictures.

    That approval is the one that takes the edits along, so an edit waits there and
    holds no step before it.
    """
    return await has_open_edits(session, engine, (project_id, {EditorStage.PICTURES}))


__all__ = ["has_unapplied_edit"]
