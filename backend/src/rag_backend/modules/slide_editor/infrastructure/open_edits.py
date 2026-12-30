"""Someone's changes in the slide editor that still wait to be applied."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    open_deck,
)
from rag_backend.modules.slide_editor.application.work import (
    Record,
    changed_slides,
    record_index,
)
from rag_backend.modules.slide_editor.bootstrap import slide_drafts
from rag_backend.modules.slide_editor.constants import EditorStage
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.infrastructure.draft_rows import hold_carousel


class StateReader(Protocol):
    """Whoever knows the state of a carousel's workflow."""

    async def get_workflow_state(self, project_id: str) -> Mapping[str, object] | None:
        """The state, or None for a carousel without a workflow."""
        ...


async def open_edits(
    session: AsyncSession,
    workflow: StateReader,
    place: tuple[str, Collection[EditorStage]],
) -> list[Record]:
    """Hold the carousel and read the slides whose saved draft differs from them.

    ``place`` is the carousel and the stages at which an edit counts. A draft of slides
    that were rewritten since does not count, because the editor does not offer it.
    """
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )

    project_id, stages = place
    repository = PostgresCarouselRepository(session)
    project = await repository.get_project_by_id(UUID(project_id))
    if project is None:
        return []
    await hold_carousel(session, project_id)
    rows = await repository.get_slides_by_project(project.id)
    state = await workflow.get_workflow_state(project_id) or {}
    try:
        deck = open_deck(CarouselSource(project, rows, dict(state)))
    except EditorRefusalError:
        return []
    if deck.stage not in stages:
        return []
    draft = await slide_drafts(session, deck).open()
    changed = changed_slides(deck.current.slides, draft.slides)
    records = deck.records_of(draft.slides)
    return [record for record in records if record_index(record) in changed]


async def has_open_edits(
    session: AsyncSession,
    workflow: StateReader,
    place: tuple[str, Collection[EditorStage]],
) -> bool:
    """Whether the carousel has any of these edits; it is held from here on."""
    return bool(await open_edits(session, workflow, place))


__all__ = ["StateReader", "has_open_edits", "open_edits"]
