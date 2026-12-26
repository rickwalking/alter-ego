"""What the slide editor's routes share: opening a carousel and naming refusals."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import ERR_CAROUSEL_NOT_FOUND
from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_workflow_user,
)
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.roles import EditorUser, UserModel
from rag_backend.api.routes.carousels.deps import (
    get_carousel_repo,
    get_strategy_registry,
)
from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
    build_editorial_workflow_service,
)
from rag_backend.api.schemas.slide_editor import (
    EditorSlideResponse,
    SlideEditorRefusal,
    SlideEditorRefusalResponse,
    SlideEditorResponse,
    SlideIssueResponse,
    SlideWorkResponse,
    TextLimitResponse,
)
from rag_backend.application.services.carousel.copy_budget_limits import FieldLimit
from rag_backend.application.services.carousel.cover_switch_guard import (
    ReopenRefusedError,
)
from rag_backend.application.services.carousel.final_review_scores import is_scored
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_RUN_IN_PROGRESS,
    CONFLICT_CODE_SLIDE_DRAFT_CHANGED,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_STATUS_IN_PROGRESS,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.modules.slide_editor.public import (
    CODE_WAITING_FOR_PICTURES,
    CarouselSource,
    DraftChangedError,
    EditorDeck,
    EditorRefusalError,
    EditorStage,
    OpenDraft,
    Painter,
    SlideDrafts,
    SlideIssue,
    SlidesHeldError,
    changed_slides,
    hold_carousel,
    open_deck,
    slide_drafts,
    slide_issues,
    text_limits,
)

_SLIDE_TYPE = "slide_type"
_PHASE_STATUS = "phase_status"

REFUSALS: dict[int | str, dict[str, object]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": SlideEditorRefusalResponse,
        "description": "Refused: locked, held by a check, or not ready",
    }
}


@dataclass(frozen=True)
class CarouselMark:
    """The stored columns of the carousel the editor acts on."""

    phase_status: str
    lock_version: int
    files_pending: bool
    texts_final: bool = False


@dataclass(frozen=True)
class OpenEditor:
    """One carousel open in the editor, for one request."""

    db: AsyncSession
    user: UserModel
    request: Request
    deck: EditorDeck
    mark: CarouselMark

    @property
    def drafts(self) -> SlideDrafts:
        """The carousel's draft."""
        return slide_drafts(self.db, self.deck)

    @property
    def painter(self) -> Painter:
        """What draws the carousel."""
        return Painter(self.deck, get_strategy_registry())

    @property
    def running(self) -> bool:
        """Whether a run is changing the carousel now."""
        stored = str(self.deck.source.state.get(_PHASE_STATUS) or "")
        return PHASE_STATUS_IN_PROGRESS in {self.mark.phase_status, stored}

    def refuse_while_busy(self) -> None:
        """Refuse a change while the slides may be rewritten or their pictures made."""
        if self.running:
            raise CarouselConflictError(
                CarouselConflict.for_code(CONFLICT_CODE_RUN_IN_PROGRESS)
            )
        if self.deck.stage is EditorStage.PICTURES:
            raise EditorRefusalError(CODE_WAITING_FOR_PICTURES)

    async def hold(self) -> None:
        """Keep the carousel as this request read it until the caller commits.

        A run that started meanwhile, or a carousel changed meanwhile, refuses the
        change: the draft would belong to slides that are no longer there.
        """
        phase_status, lock_version = await hold_carousel(
            self.db, str(self.deck.project.id)
        )
        if phase_status == PHASE_STATUS_IN_PROGRESS:
            raise CarouselConflictError(
                CarouselConflict.for_code(CONFLICT_CODE_RUN_IN_PROGRESS)
            )
        if lock_version != self.mark.lock_version:
            raise DraftChangedError


def _refusal(
    code: str, slide_index: int | None, issues: Sequence[SlideIssue]
) -> HTTPException:
    detail = SlideEditorRefusal(
        code=code,
        slide_index=slide_index,
        issues=[SlideIssueResponse.of(issue) for issue in issues],
    )
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail.model_dump()
    )


@contextmanager
def named_refusals() -> Iterator[None]:
    """Answer 409 when someone saved first and 422 with a code for any refusal."""
    try:
        yield
    except DraftChangedError as exc:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_SLIDE_DRAFT_CHANGED)
        ) from exc
    except SlidesHeldError as exc:
        raise _refusal(exc.code, exc.slide_index, exc.issues) from exc
    except ReopenRefusedError as exc:
        raise _refusal(exc.reason, None, ()) from exc
    except EditorRefusalError as exc:
        raise _refusal(exc.code, exc.slide_index, ()) from exc


async def _carousel(db: AsyncSession, project_id: UUID) -> CarouselProject:
    project = await get_carousel_repo(db).get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=ERR_CAROUSEL_NOT_FOUND)
    return project


async def open_carousel(
    project_id: UUID, db: Annotated[AsyncSession, Depends(get_db)], user: EditorUser
) -> CarouselProject:
    """Only the carousel's own fields, for a user who may open it."""
    await get_carousel_project_for_workflow_user(db, project_id, user)
    return await _carousel(db, project_id)


@dataclass(frozen=True)
class EditorCall:
    """Who asks, over which connection."""

    request: Request
    db: Annotated[AsyncSession, Depends(get_db)]
    user: EditorUser


async def open_editor(
    project_id: UUID, call: Annotated[EditorCall, Depends()]
) -> OpenEditor:
    """The carousel, for a user who may open it."""
    db, user, request = call.db, call.user, call.request
    row = await get_carousel_project_for_workflow_user(db, project_id, user)
    texts_final = (
        bool(row.is_public)
        and row.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
        and await is_scored(db, str(project_id))
    )
    mark = CarouselMark(
        phase_status=str(row.phase_status or ""),
        lock_version=int(row.lock_version or 1),
        files_pending=row.needs_republish_since is not None,
        texts_final=texts_final,
    )
    project = await _carousel(db, project_id)
    rows = await get_carousel_repo(db).get_slides_by_project(project_id)
    engine = build_editorial_workflow_service(request)
    state = await engine.get_workflow_state(str(project_id)) or {}
    with named_refusals():
        deck = open_deck(CarouselSource(project, rows, dict(state)))
    return OpenEditor(db, user, request, deck, mark)


OpenEditorDep = Annotated[OpenEditor, Depends(open_editor)]
OpenCarouselDep = Annotated[CarouselProject, Depends(open_carousel)]


def _limits(
    by_language: Mapping[str, Mapping[str, FieldLimit]],
) -> dict[str, dict[str, TextLimitResponse]]:
    return {
        language: {
            path: TextLimitResponse(
                max_characters=limit.max_characters,
                max_lines=limit.max_lines,
                max_words=limit.max_words,
                min_words=limit.min_words,
            )
            for path, limit in limits.items()
        }
        for language, limits in by_language.items()
    }


def editor_response(editor: OpenEditor, draft: OpenDraft) -> SlideEditorResponse:
    """Everything the page shows around the drawing."""
    deck, limits = editor.deck, text_limits(editor.deck)
    types = [str(record.get(_SLIDE_TYPE) or "") for record in deck.records]
    return SlideEditorResponse(
        revision=draft.token.revision,
        based_on=draft.token.based_on,
        saved_at=draft.saved_at,
        title=deck.project.title or deck.project.topic,
        stage=deck.stage,
        languages=list(deck.languages),
        running=editor.running,
        changed=bool(changed_slides(deck.current.slides, draft.slides)),
        files_pending=editor.mark.files_pending,
        texts_final=editor.mark.texts_final,
        slides=[
            EditorSlideResponse.model_validate({
                **SlideWorkResponse.values(slide),
                _SLIDE_TYPE: slide_type,
                "limits": _limits(limits[slide.index]),
            })
            for slide, slide_type in zip(draft.slides, types, strict=True)
        ],
        issues=[
            SlideIssueResponse.of(issue) for issue in slide_issues(deck, draft.slides)
        ],
    )


__all__ = [
    "REFUSALS",
    "OpenCarouselDep",
    "OpenEditor",
    "OpenEditorDep",
    "editor_response",
    "named_refusals",
]
