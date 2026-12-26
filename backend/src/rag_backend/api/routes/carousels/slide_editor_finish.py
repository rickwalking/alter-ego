"""``POST /carousels/{id}/editor/finish``: the draft becomes the carousel's own slides.

Before the final approval it is the approval of the current step with the edited slides,
queued like any other. On a finished carousel it is the slide edit and the republish, so
the earlier files are served until the new ones are ready.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from rag_backend.api.dependencies.editorial import get_editorial_workflow_handlers
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.deps import get_carousel_slide_edit_service
from rag_backend.api.routes.carousels.editorial_workflow import (
    ResumeCall,
    accept_resume,
)
from rag_backend.api.routes.carousels.republish import republish_carousel_files
from rag_backend.api.routes.carousels.slide_editor_fit import unfit_texts
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenEditor,
    OpenEditorDep,
    named_refusals,
)
from rag_backend.api.routes.carousels.text_review import announce_withdrawal
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.carousel_workflow import (
    EditorialStructuredFeedback,
    EditorialWorkflowResumeRequest,
    LocalizedSlideReview,
)
from rag_backend.api.schemas.slide_editor import (
    DraftTokenBody,
    FinishSlidesResponse,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    SlideEditCommand,
)
from rag_backend.domain.constants.carousel_workflow import (
    REVIEW_ACTION_APPROVE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_AI_ENDPOINTS
from rag_backend.modules.editorial import EditorialWorkflowHandlers
from rag_backend.modules.slide_editor.public import (
    CODE_NOTHING_TO_FINISH,
    CODE_SLIDES_NOT_APPROVED,
    CODE_TEXT_TOO_LARGE,
    DraftChangedError,
    EditorRefusalError,
    OpenDraft,
    changed_slides,
    refuse_unfinished,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

EditedSlides = list[dict[str, object]]


@dataclass(frozen=True)
class Finishing:
    """The open editor and what queues an approval."""

    editor: OpenEditorDep
    handlers: Annotated[
        EditorialWorkflowHandlers, Depends(get_editorial_workflow_handlers)
    ]


@router.post(
    "/{project_id}/editor/finish",
    summary="Make the edited slides the carousel's own",
    responses={status.HTTP_409_CONFLICT: {"model": CarouselConflictResponse}},
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def finish_slides(
    request: Request,
    body: DraftTokenBody,
    finishing: Annotated[Finishing, Depends()],
) -> FinishSlidesResponse:
    """Finish with every slide approved; the draft closes in the same transaction."""
    editor = finishing.editor
    drafts, project_id = editor.drafts, str(editor.deck.project.id)
    with named_refusals():
        editor.refuse_while_busy()
        opened = await drafts.open()
        if opened.token != body.to_token():
            raise DraftChangedError
        if not all(slide.approved for slide in opened.slides):
            raise EditorRefusalError(CODE_SLIDES_NOT_APPROVED)
        refuse_unfinished(editor.deck, opened.slides)
        edited = _edited(editor, opened)
        if edited:
            await drafts.finish(opened.token, opened.slides, str(editor.user.id))
        if editor.deck.finished:
            withdrawn = await _make_files(editor, opened, edited)
            return FinishSlidesResponse(
                outcome="approval_needed" if withdrawn else "files_made"
            )
    call = ResumeCall(
        request, editor.db, editor.user, finishing.handlers, _feedback(edited)
    )
    await accept_resume(call, UUID(project_id), _approval(editor, edited))
    return FinishSlidesResponse(outcome="review_continues")


def _edited(editor: OpenEditor, opened: OpenDraft) -> EditedSlides:
    """The records of the slides that differ from the carousel's own."""
    changed = changed_slides(editor.deck.current.slides, opened.slides)
    records = editor.deck.records_of(opened.slides)
    return [
        record
        for slide, record in zip(opened.slides, records, strict=True)
        if slide.index in changed
    ]


async def _make_files(
    editor: OpenEditor, opened: OpenDraft, edited: EditedSlides
) -> bool:
    """Store the edited slides and make the files again; True without an approval now.

    A changed text of a company's carousel takes the approval back: it was given to
    another text, whose scores no longer count.

    Slides stored by a finish whose files failed have nothing to edit any more, only
    files to make.
    """
    if not edited and not editor.mark.files_pending:
        raise EditorRefusalError(CODE_NOTHING_TO_FINISH)
    project_id, withdrawn = str(editor.deck.project.id), False
    if edited:
        service = get_carousel_slide_edit_service(editor.request, editor.db)
        result = await service.edit(
            SlideEditCommand(
                project_id=project_id,
                phase_status=editor.mark.phase_status,
                lock_version=editor.mark.lock_version,
                policy_version=editor.deck.project.presentation_policy_version,
                actor_user_id=str(editor.user.id),
                edited_slides=edited,
            )
        )
        withdrawn = result.approval_withdrawn
        await announce_withdrawal(project_id, withdrawn=withdrawn)
    try:
        await republish_carousel_files(editor.db, project_id)
    except RuntimeError as exc:
        await _name_unfit(editor, opened, exc)
        raise
    return withdrawn


async def _name_unfit(
    editor: OpenEditor, opened: OpenDraft, cause: RuntimeError
) -> None:
    """Name the slide whose text stopped the export, when that is what did."""
    every = [slide.index for slide in opened.slides]
    for issue in await unfit_texts(editor, opened.slides, every):
        raise EditorRefusalError(CODE_TEXT_TOO_LARGE, issue.slide_index) from cause


def _feedback(edited: EditedSlides) -> dict[str, object] | None:
    """The edited slides as the worker applies them; the draft cleaned their texts."""
    return {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: edited} if edited else None


def _approval(
    editor: OpenEditor, edited: EditedSlides
) -> EditorialWorkflowResumeRequest:
    """The approval a reviewer would send from the review page."""
    slides = [LocalizedSlideReview.model_validate(record) for record in edited]
    return EditorialWorkflowResumeRequest(
        action=REVIEW_ACTION_APPROVE,
        expected_version=editor.mark.lock_version,
        structured_feedback=(
            EditorialStructuredFeedback(edited_localized_slides=slides)
            if slides
            else None
        ),
    )


__all__ = ["router"]
