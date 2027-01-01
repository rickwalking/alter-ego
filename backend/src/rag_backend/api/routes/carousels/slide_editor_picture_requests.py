"""``/carousels/{id}/editor/picture-requests``: another picture for one slide.

A person says what they want and in which style. It is drawn in the background, and what
comes of it is read here. Nothing changes on the slide until they use the picture.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.slide_picture_request import (
    DesignerOrder,
    slide_designer,
)
from rag_backend.api.middleware.rate_limiting import limiter, user_or_address_key
from rag_backend.api.routes.carousels.slide_editor_reword import counted_editor
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenCarouselDep,
    OpenEditor,
    named_refusals,
)
from rag_backend.api.schemas.slide_picture_request import (
    AskPictureBody,
    PictureRequestResponse,
    PictureRequestsResponse,
    style_of,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_SLIDE_PICTURE
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import CHOSEN_PICTURES_DIR
from rag_backend.modules.slide_editor.public import (
    CODE_UNKNOWN_TEXT,
    EditorRefusalError,
    PictureRequest,
    PictureRun,
    RequestState,
    ShownPicture,
    SlideWork,
    hold_carousel,
    newest_by_slide,
    picture_file,
    picture_log,
    pictures_left,
    refuse_without_pictures,
    refuse_without_place,
    shown_picture,
    slide_pictures,
    slide_wish,
    small_picture,
    start_picture,
)
from rag_backend.modules.studio_companies import take_picture_request

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

_PATH = "/{project_id}/editor/picture-requests"


def _small(project: CarouselProject, picture: str | None) -> str | None:
    if picture is None:
        return None
    file = picture_file(project, f"{CHOSEN_PICTURES_DIR}/{picture}")
    return small_picture(file) if file is not None else None


def _response(
    project: CarouselProject, known: Sequence[PictureRequest]
) -> PictureRequestsResponse:
    return PictureRequestsResponse(
        requests=[
            PictureRequestResponse.of(each, _small(project, each.picture))
            for each in newest_by_slide(known)
        ],
        left=pictures_left(known),
        style=style_of(project.image_style),
    )


@router.get(_PATH, summary="What came of the pictures asked for on slides")
async def picture_requests(
    carousel: OpenCarouselDep, db: Annotated[AsyncSession, Depends(get_db)]
) -> PictureRequestsResponse:
    """The newest request of each slide, with a small picture when it is ready."""
    known = await slide_pictures(db, str(carousel.id)).known()
    await db.commit()
    return await asyncio.to_thread(_response, carousel, known)


async def _slide_of(editor: OpenEditor, index: int) -> SlideWork:
    """The slide as it is saved now; refused when the carousel has none there."""
    opened = await editor.drafts.open()
    found = next((each for each in opened.slides if each.index == index), None)
    if found is None:
        raise EditorRefusalError(CODE_UNKNOWN_TEXT, index)
    return found


def _request(
    editor: OpenEditor, body: AskPictureBody, shown: ShownPicture
) -> PictureRequest:
    now = datetime.now(UTC)
    return PictureRequest(
        id=uuid4(),
        project_id=str(editor.deck.project.id),
        slide_index=body.slide_index,
        user_id=str(editor.user.id),
        state=RequestState.READING,
        wish=body.wish,
        style=body.style.value,
        source=shown.source,
        scene=shown.scene,
        created_at=now,
        beat_at=now,
    )


@router.post(
    _PATH,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ask for another picture on one slide",
)
@limiter.limit(RATE_LIMIT_SLIDE_PICTURE, key_func=user_or_address_key)
async def ask_picture(
    request: Request,
    body: AskPictureBody,
    editor: Annotated[OpenEditor, Depends(counted_editor)],
) -> PictureRequestsResponse:
    """Take the wish and start; one slide waits for one picture at a time."""
    del request
    db, project = editor.db, editor.deck.project
    pictures = slide_pictures(db, str(project.id))
    with named_refusals():
        await asyncio.to_thread(refuse_without_pictures, editor.deck)
        slide = await _slide_of(editor, body.slide_index)
        refuse_without_place(editor.deck, slide)
        await hold_carousel(db, str(project.id))
        known = await pictures.known()
        shown = await asyncio.to_thread(
            shown_picture, editor.deck, (slide.index, body.picture), known
        )
        asked = _request(editor, body, shown)
        await take_picture_request(db)
        await pictures.ask(asked)
    order = DesignerOrder(project, str(editor.user.id), shown.style)
    designer = await slide_designer(db, order)
    await db.commit()
    start_picture(
        PictureRun(
            asked, slide_wish(editor.deck, slide, asked), designer, picture_log()
        )
    )
    return await asyncio.to_thread(_response, project, [asked, *known])


__all__ = ["router"]
