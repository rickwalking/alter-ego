"""``POST /carousels/{id}/editor/reword``: other words for a small piece of a slide.

It answers with a suggestion and stores nothing. Accepting one is an ordinary save.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from rag_backend.api.dependencies.slide_reword import slide_writer
from rag_backend.api.middleware.rate_limiting import limiter, user_or_address_key
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenEditor,
    OpenEditorDep,
    named_refusals,
)
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.slide_reword import (
    RewordSlideRequest,
    SlideSuggestionResponse,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.rate_limits import (
    RATE_LIMIT_SLIDE_REWORD,
    RATE_LIMIT_USER_STATE,
)
from rag_backend.modules.slide_editor.public import (
    CODE_WRITER_UNAVAILABLE,
    DraftChangedError,
    WriterUnavailableError,
    start_rewording,
)
from rag_backend.modules.studio_companies import take_request

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)


def counted_editor(request: Request, editor: OpenEditorDep) -> OpenEditor:
    """The open carousel; the rate limit counts by person."""
    setattr(request.state, RATE_LIMIT_USER_STATE, str(editor.user.id))
    return editor


@router.post(
    "/{project_id}/editor/reword",
    summary="Ask the writer for other words in one place",
    responses={
        409: {"model": CarouselConflictResponse},
        503: {"description": CODE_WRITER_UNAVAILABLE},
    },
)
@limiter.limit(RATE_LIMIT_SLIDE_REWORD, key_func=user_or_address_key)
async def reword_slide(
    request: Request,
    body: RewordSlideRequest,
    editor: Annotated[OpenEditor, Depends(counted_editor)],
) -> SlideSuggestionResponse:
    """A suggestion the slide's checks accept, or a refusal that says there is none.

    The connection goes back before the model is asked, so a slow answer holds none.
    """
    with named_refusals():
        editor.refuse_while_busy()
        opened = await editor.drafts.open()
        if opened.token != body.to_token():
            raise DraftChangedError
        fixed = frozenset({LANGUAGE_PT} if editor.mark.texts_final else ())
        asked = body.to_request(fixed)
        rewording = start_rewording(editor.deck, opened.slides, asked)
        writer = await slide_writer(
            editor.db, str(editor.deck.project.id), str(editor.user.id)
        )
        await take_request(editor.db)
        await editor.db.commit()
        await editor.db.close()
        try:
            suggestion = await rewording.suggest(writer)
        except WriterUnavailableError as exc:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, detail=CODE_WRITER_UNAVAILABLE
            ) from exc
    return SlideSuggestionResponse.of(suggestion)


__all__ = ["router"]
