"""``POST /carousels/{id}/editor/finish``: the draft becomes the carousel's own slides.

Before the final approval it is the approval of the pictures with the edited slides,
queued like any other. On a finished carousel it is the slide edit and the republish, so
the earlier files are served until the new ones are ready.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.deps import get_carousel_slide_edit_service
from rag_backend.api.routes.carousels.republish import (
    make_files_that_miss,
    republish_carousel_files,
)
from rag_backend.api.routes.carousels.slide_editor_decision import (
    Deciding,
    EditedSlides,
    decide_step,
    edited_records,
)
from rag_backend.api.routes.carousels.slide_editor_fit import unfit_texts
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenEditor,
    named_refusals,
)
from rag_backend.api.routes.carousels.text_review import announce_withdrawal
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.slide_editor import (
    DraftTokenBody,
    FinishSlidesResponse,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    SlideEditCommand,
)
from rag_backend.domain.carousel_files import misses_files
from rag_backend.domain.constants.carousel_workflow import (
    REVIEW_ACTION_APPROVE,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_AI_ENDPOINTS
from rag_backend.modules.slide_editor.public import (
    CODE_NOTHING_TO_FINISH,
    CODE_SLIDES_NOT_APPROVED,
    CODE_WAITING_FOR_PICTURES,
    DraftChangedError,
    EditorRefusalError,
    EditorStage,
    OpenDraft,
    refuse_unfinished,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)


@router.post(
    "/{project_id}/editor/finish",
    summary="Make the edited slides the carousel's own",
    responses={status.HTTP_409_CONFLICT: {"model": CarouselConflictResponse}},
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def finish_slides(
    request: Request,
    body: DraftTokenBody,
    deciding: Annotated[Deciding, Depends()],
) -> FinishSlidesResponse:
    """Finish with every slide approved; the draft closes in the same transaction."""
    editor = deciding.editor
    drafts = editor.drafts
    with named_refusals():
        editor.refuse_while_busy()
        _refuse_before_pictures(editor)
        opened = await drafts.open()
        if opened.token != body.to_token():
            raise DraftChangedError
        if not all(slide.approved for slide in opened.slides):
            raise EditorRefusalError(CODE_SLIDES_NOT_APPROVED)
        refuse_unfinished(editor.deck, opened.slides)
        edited = edited_records(editor, opened)
        await _close_draft(editor, opened, edited)
        if editor.deck.finished:
            withdrawn = await _make_files(editor, opened, edited)
            return FinishSlidesResponse(
                outcome="approval_needed" if withdrawn else "files_made"
            )
    await decide_step(deciding, REVIEW_ACTION_APPROVE, edited)
    return FinishSlidesResponse(outcome="review_continues")


async def _close_draft(
    editor: OpenEditor, opened: OpenDraft, edited: EditedSlides
) -> None:
    """Close the draft with its edits, or with the approvals of unchanged slides.

    Those approvals count for this decision only, not for the pictures that a later
    review may ask for. On a finished carousel no edit means no decision.
    """
    user_id = str(editor.user.id)
    if edited:
        await editor.drafts.finish(opened.token, opened.slides, user_id)
    elif not editor.deck.finished:
        await editor.drafts.hand_over(opened.token, user_id)


def _refuse_before_pictures(editor: OpenEditor) -> None:
    """There is one approval, with the pictures there."""
    if editor.deck.finished:
        return
    if editor.deck.stage is not EditorStage.PICTURES or editor.in_progress:
        raise EditorRefusalError(CODE_WAITING_FOR_PICTURES)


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
    missing = misses_files(editor.deck.project)
    make = make_files_that_miss if missing else republish_carousel_files
    try:
        await make(editor.db, project_id)
    except HTTPException as exc:
        await _name_unfit(editor, opened, exc)
        raise
    return withdrawn


async def _name_unfit(
    editor: OpenEditor, opened: OpenDraft, cause: HTTPException
) -> None:
    """Name the slide whose text stopped the export, when that is what did."""
    every = [slide.index for slide in opened.slides]
    for issue in await unfit_texts(editor, opened.slides, every):
        raise EditorRefusalError(issue.code, issue.slide_index) from cause


__all__ = ["router"]
