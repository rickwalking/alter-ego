"""Decide a step of the workflow with the slides edited in the editor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from rag_backend.api.dependencies.editorial import get_editorial_workflow_handlers
from rag_backend.api.routes.carousels.editorial_workflow import (
    ResumeCall,
    accept_resume,
)
from rag_backend.api.routes.carousels.slide_editor_support import (
    OpenEditor,
    OpenEditorDep,
)
from rag_backend.api.schemas.carousel_workflow import (
    EditorialStructuredFeedback,
    EditorialWorkflowResumeRequest,
    LocalizedSlideReview,
)
from rag_backend.domain.constants.carousel_workflow import (
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.modules.editorial import EditorialWorkflowHandlers
from rag_backend.modules.slide_editor.public import OpenDraft, changed_slides

EditedSlides = list[dict[str, object]]


@dataclass(frozen=True)
class Deciding:
    """The open editor and what queues a decision."""

    request: Request
    editor: OpenEditorDep
    handlers: Annotated[
        EditorialWorkflowHandlers, Depends(get_editorial_workflow_handlers)
    ]


def edited_records(editor: OpenEditor, opened: OpenDraft) -> EditedSlides:
    """The records of the slides that differ from the carousel's own."""
    changed = changed_slides(editor.deck.current.slides, opened.slides)
    records = editor.deck.records_of(opened.slides)
    return [
        record
        for slide, record in zip(opened.slides, records, strict=True)
        if slide.index in changed
    ]


def edits_feedback(edited: EditedSlides) -> dict[str, object] | None:
    """The edited slides as the worker applies them; the draft cleaned their texts."""
    return {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: edited} if edited else None


async def decide_step(deciding: Deciding, action: str, edited: EditedSlides) -> None:
    """Queue the decision a reviewer would send from the review page."""
    editor = deciding.editor
    slides = [LocalizedSlideReview.model_validate(record) for record in edited]
    body = EditorialWorkflowResumeRequest(
        action=action,
        expected_version=editor.mark.lock_version,
        structured_feedback=(
            EditorialStructuredFeedback(edited_localized_slides=slides)
            if slides
            else None
        ),
    )
    call = ResumeCall(
        deciding.request,
        editor.db,
        editor.user,
        deciding.handlers,
        edits_feedback(edited),
    )
    await accept_resume(call, editor.deck.project.id, body)


__all__ = [
    "Deciding",
    "EditedSlides",
    "decide_step",
    "edited_records",
    "edits_feedback",
]
