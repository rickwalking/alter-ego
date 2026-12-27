"""Whether someone's changes in the slide editor still wait to be applied."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.editorial.public import EditorialWorkflowEngine
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorRefusalError,
    EditorStage,
    changed_slides,
    hold_carousel,
    open_deck,
    slide_drafts,
)


async def has_unapplied_edit(
    session: AsyncSession, engine: EditorialWorkflowEngine, project_id: str
) -> bool:
    """Hold the carousel and compare its slides with the saved draft of them.

    The approval of the pictures is the one that takes the edits along, so an edit waits
    there and holds no step before it. A draft of slides that were rewritten since does
    not count, because the editor does not offer it either.
    """
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )

    await hold_carousel(session, project_id)
    repository = PostgresCarouselRepository(session)
    project = await repository.get_project_by_id(UUID(project_id))
    if project is None:
        return False
    rows = await repository.get_slides_by_project(project.id)
    state = await engine.get_workflow_state(project_id) or {}
    try:
        deck = open_deck(CarouselSource(project, rows, dict(state)))
    except EditorRefusalError:
        return False
    if deck.stage is not EditorStage.PICTURES:
        return False
    draft = await slide_drafts(session, deck).open()
    return bool(changed_slides(deck.current.slides, draft.slides))


__all__ = ["has_unapplied_edit"]
