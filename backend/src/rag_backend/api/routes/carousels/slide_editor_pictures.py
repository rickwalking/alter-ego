"""``POST /carousels/{id}/editor/pictures``: the pictures of the written slides.

They start by themselves once the texts pass the checks. A person asks for them when a
check held the texts, or when the carousel is older than that.
"""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Sequence
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, status

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.slide_editor_decision import (
    Deciding,
    EditedSlides,
    decide_step,
    edited_records,
    edits_feedback,
)
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenEditor,
    named_refusals,
)
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.slide_editor import (
    DraftTokenBody,
    LowVoiceSlide,
    SlidePicturesResponse,
    StartPicturesResponse,
)
from rag_backend.application.services.carousel.claims_approval import (
    deck_to_approve,
    slides_under_minimum,
)
from rag_backend.application.services.carousel.editorial_workflow_service_helpers import (
    validate_content_approve_persona_score,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_DESIGN,
    PHASE_IMAGES,
    PHASE_STATUS_FAILED,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_AI_ENDPOINTS
from rag_backend.modules.dashboard_autopilot import (
    PictureStart,
    StopReason,
    read_picture_start,
    start_pictures_by_itself,
)
from rag_backend.modules.slide_editor.public import (
    CODE_PICTURES_STARTED,
    CODE_VOICE_TOO_LOW,
    CODE_WAITING_FOR_PICTURES,
    DraftChangedError,
    EditorRefusalError,
    EditorStage,
    PictureState,
    SlideWork,
    refuse_unfinished,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

_STARTS = {
    PictureStart.ASKED: PictureState.ASKED,
    PictureStart.HELD: PictureState.HELD,
    PictureStart.BY_ITSELF: PictureState.STARTING,
}


_MADE_AFTER = {
    PHASE_DESIGN: PictureState.MAKING,
    PHASE_IMAGES: PictureState.MAKING,
}
"""The workflow still says the step before the pictures while they are drawn."""


async def slide_pictures(editor: OpenEditor) -> SlidePicturesResponse | None:
    """Where the pictures are; None once the final files exist."""
    if editor.deck.finished:
        return None
    if editor.mark.phase_status == PHASE_STATUS_FAILED:
        return SlidePicturesResponse(state=PictureState.FAILED)
    drawn = editor.deck.stage is EditorStage.PICTURES
    if drawn and (editor.mark.runs.approves_pictures or not editor.in_progress):
        return SlidePicturesResponse(state=PictureState.READY)
    if editor.in_progress:
        phase = editor.deck.source.state.get("current_phase")
        state = _MADE_AFTER.get(str(phase), PictureState.STARTING)
        return SlidePicturesResponse(state=state)
    view = await read_picture_start(editor.db, str(editor.deck.project.id))
    low = {}
    if view.reason is StopReason.VOICE_SCORE:
        low = slides_under_minimum(editor.deck.source.state)
    return SlidePicturesResponse(
        state=_STARTS[view.start],
        reason=view.reason.value if view.reason else None,
        detail=view.detail,
        low_voice=[LowVoiceSlide(slide_index=i, score=n) for i, n in low.items()],
    )


async def refuse_without_picture(
    editor: OpenEditor, slides: Sequence[SlideWork], approving: Collection[int]
) -> None:
    """Refuse to approve a slide whose picture is not there yet.

    A slide that shows a colour or a gradient instead of its picture needs none.
    """
    if editor.deck.finished or not approving:
        return
    drawing = await asyncio.to_thread(
        editor.painter.drawing, slides, LANGUAGE_PT, f"{editor.deck.project.id}/"
    )
    waiting = sorted(set(approving) & set(drawing.without_picture))
    if waiting:
        raise EditorRefusalError(CODE_WAITING_FOR_PICTURES, waiting[0])


def _voice_holds(editor: OpenEditor, edited: EditedSlides) -> bool:
    """Whether the voice score of the texts still stops the approval."""
    state = cast(CarouselWorkflowState, dict(editor.deck.source.state))
    try:
        validate_content_approve_persona_score(
            deck_to_approve(state, edits_feedback(edited))
        )
    except ValueError:
        return True
    return False


@router.post(
    "/{project_id}/editor/pictures",
    summary="Make the pictures of the slides as they are written now",
    responses={status.HTTP_409_CONFLICT: {"model": CarouselConflictResponse}},
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def start_pictures(
    request: Request,
    body: DraftTokenBody,
    deciding: Annotated[Deciding, Depends()],
) -> StartPicturesResponse:
    """Approve the texts with what was edited, and let the pictures follow.

    A text a person rewrote is not held for its voice score. When it holds another one,
    the texts are judged again first, and the pictures start when they pass.
    """
    del request
    editor = deciding.editor
    user_id = str(editor.user.id)
    with named_refusals():
        editor.refuse_while_busy()
        if editor.deck.stage is not EditorStage.REVIEW or editor.in_progress:
            raise EditorRefusalError(CODE_PICTURES_STARTED)
        opened = await editor.drafts.open()
        if opened.token != body.to_token():
            raise DraftChangedError
        refuse_unfinished(editor.deck, opened.slides)
        edited = edited_records(editor, opened)
        judged = _voice_holds(editor, edited)
        if judged and not edited:
            raise EditorRefusalError(CODE_VOICE_TOO_LOW)
        if edited:
            await editor.drafts.hand_over(opened.token, user_id)
    await start_pictures_by_itself(editor.db, str(editor.deck.project.id), user_id)
    action = REVIEW_ACTION_REVISE if judged else REVIEW_ACTION_APPROVE
    await decide_step(deciding, action, edited)
    return StartPicturesResponse(outcome="checking_voice" if judged else "started")


__all__ = ["refuse_without_picture", "router", "slide_pictures"]
