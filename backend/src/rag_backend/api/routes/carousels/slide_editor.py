"""``/carousels/{id}/editor``: the draft of the slides and its drawing.

Reading writes nothing, so a carousel nobody edits keeps its slides and files. A save
names the draft it started from and answers 409 when someone saved first.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse

from rag_backend.api.constants import ERR_IMAGE_NOT_FOUND
from rag_backend.api.picture_response import Picture, PictureResponse
from rag_backend.api.routes.carousels.slide_editor_fit import (
    unfit_texts,
    unreadable_texts,
    worked_on,
)
from rag_backend.api.routes.carousels.slide_editor_phrases import phrase_warnings
from rag_backend.api.routes.carousels.slide_editor_pictures import (
    refuse_without_picture,
    slide_pictures,
)
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenCarouselDep,
    OpenEditor,
    OpenEditorDep,
    editor_response,
    named_refusals,
)
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.slide_editor import (
    Language,
    SaveSlidesRequest,
    SlideDrawingResponse,
    SlideEditorResponse,
    SlideIssueResponse,
    SlideVersionResponse,
    SlideVersionSlidesResponse,
    SlideWorkResponse,
)
from rag_backend.modules.slide_editor.public import (
    DraftChangedError,
    DraftVersion,
    OpenDraft,
    SlidesHeldError,
    SlideWork,
    accept,
    drawing_file,
    following_signature,
    newly_approved,
    placed_on,
    refuse_gone_pictures,
    refuse_held,
    with_credits,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

PATH_EDITOR = "/{project_id}/editor"
ERR_VERSION_NOT_FOUND = "slide_version_not_found"
_NO_STORE_HEADERS = {"Cache-Control": "no-store"}
_FILES_URL = "/api/carousels/{project_id}/editor/files/"


@router.get(PATH_EDITOR, summary="Open the slides in the editor")
async def open_slides(editor: OpenEditorDep) -> SlideEditorResponse:
    """The saved draft, or the carousel's own slides when nobody edited them."""
    return await _answer(editor, await editor.drafts.open())


@router.put(
    PATH_EDITOR,
    summary="Save the slides being edited",
    responses={status.HTTP_409_CONFLICT: {"model": CarouselConflictResponse}},
)
async def save_slides(
    body: SaveSlidesRequest, editor: OpenEditorDep
) -> SlideEditorResponse:
    """Store the draft; the carousel's slides and files stay as they are.

    A slide approved by this save passes the carousel's checks first, and an approved
    one is refused any change.
    """
    drafts, seen = editor.drafts, body.to_token()
    with named_refusals():
        editor.refuse_while_busy()
        opened = await drafts.open()
        if opened.token != seen:
            raise DraftChangedError
        slides = accept(opened.slides, [slide.to_work() for slide in body.slides])
        slides = following_signature(opened.slides, slides, editor.deck.project)
        refuse_gone_pictures(editor.deck.project, opened.slides, slides)
        slides = with_credits(editor.deck.project, slides)
        await _refuse_unfit(editor, slides, newly_approved(opened.slides, slides))
        await editor.hold()
        saved = await drafts.save(seen, slides, str(editor.user.id))
    await editor.db.commit()
    return await _answer(editor, saved)


async def _answer(editor: OpenEditor, draft: OpenDraft) -> SlideEditorResponse:
    answer = editor_response(editor, draft, await slide_pictures(editor))
    answer.issues.extend(await phrase_warnings(editor, draft.slides))
    return answer


async def _refuse_unfit(
    editor: OpenEditor, slides: tuple[SlideWork, ...], approving: frozenset[int]
) -> None:
    """Refuse an approval the checks hold, or whose text the export refuses.

    A slide of finished files that nobody changed passed when it was made: it stays.
    """
    refuse_held(editor.deck, slides, approving)
    await refuse_without_picture(editor, slides, approving)
    measured = (
        approving & worked_on(editor, slides) if editor.deck.finished else approving
    )
    found = await unfit_texts(editor, slides, measured)
    if found:
        raise SlidesHeldError(found)


async def _version(editor: OpenEditor, number: int) -> DraftVersion:
    versions = await editor.drafts.rows.versions()
    found = next((each for each in versions if each.number == number), None)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=ERR_VERSION_NOT_FOUND)
    return found


@router.get(f"{PATH_EDITOR}/drawing/{{lang}}", summary="Draw the slides being edited")
async def draw_slides(
    lang: Language,
    editor: OpenEditorDep,
    version: Annotated[int | None, Query(ge=1)] = None,
) -> SlideDrawingResponse:
    """The page the final files are made from, with each text marked by its path.

    With ``version``, a kept version is drawn instead of the draft.
    """
    opened = await editor.drafts.open()
    slides = opened.slides
    if version is not None:
        kept = await _version(editor, version)
        slides = placed_on(editor.deck.current.slides, kept.slides)
    files_url = _FILES_URL.format(project_id=editor.deck.project.id)
    with named_refusals():
        drawing = await asyncio.to_thread(
            editor.painter.drawing, slides, lang, files_url
        )
    return SlideDrawingResponse(
        revision=opened.token.revision,
        page=drawing.page,
        slide_selector=drawing.slide_selector,
        page_width=drawing.page_width,
        page_height=drawing.page_height,
        without_picture=list(drawing.without_picture),
        without_own_picture=list(drawing.without_own_picture),
        backgrounds=drawing.backgrounds,
        palette=list(drawing.palette),
    )


@router.get(
    f"{PATH_EDITOR}/slides/{{number}}/readability/{{lang}}",
    summary="Whether the saved look of a slide leaves its texts readable",
)
async def check_readability(
    number: int, lang: Language, editor: OpenEditorDep
) -> list[SlideIssueResponse]:
    """Nothing when every text can be read, or when nobody styled the slide."""
    opened = await editor.drafts.open()
    if number not in {slide.index for slide in opened.slides}:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    with named_refusals():
        found = await unreadable_texts(editor, opened.slides, (lang, {number}))
    return [SlideIssueResponse.of(issue) for issue in found]


@router.get(
    f"{PATH_EDITOR}/files/{{name:path}}",
    summary="A picture or font a drawing refers to",
    response_class=FileResponse,
)
async def get_drawing_file(name: str, carousel: OpenCarouselDep) -> FileResponse:
    """The artwork itself: the preview route answers with the finished slide.

    A picture that is not made yet comes later under the same name, so nothing may
    keep the answer that it is missing.
    """
    found = drawing_file(carousel, name)
    if found is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=ERR_IMAGE_NOT_FOUND,
            headers=_NO_STORE_HEADERS,
        )
    return PictureResponse(
        Picture(file=found, kept_in=Path(carousel.output_dir or found.parent))
    )


@router.get(f"{PATH_EDITOR}/versions", summary="List the kept versions")
async def list_versions(editor: OpenEditorDep) -> list[SlideVersionResponse]:
    """The newest first."""
    versions = await editor.drafts.rows.versions()
    return [SlideVersionResponse.of(version) for version in versions]


@router.get(f"{PATH_EDITOR}/versions/{{number}}", summary="Open one kept version")
async def open_version(
    number: int, editor: OpenEditorDep
) -> SlideVersionSlidesResponse:
    """Its slides, to look at or to put back with an ordinary save."""
    version = await _version(editor, number)
    slides = placed_on(editor.deck.current.slides, version.slides)
    return SlideVersionSlidesResponse(
        **SlideVersionResponse.of(version).model_dump(),
        slides=[SlideWorkResponse.of(slide) for slide in slides],
    )


__all__ = ["router"]
