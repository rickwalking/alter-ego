"""What the slide editor's routes share: opening a carousel and naming refusals."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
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
    FontResponse,
    IconResponse,
    SignatureResponse,
    SlideEditorRefusal,
    SlideEditorRefusalResponse,
    SlideEditorResponse,
    SlideIssueResponse,
    SlidePicturesResponse,
    SlideWorkResponse,
    TextLimitResponse,
)
from rag_backend.application.services.carousel.copy_budget_limits import FieldLimit
from rag_backend.application.services.carousel.cover_switch_guard import (
    ReopenRefusedError,
)
from rag_backend.application.services.carousel.final_review_scores import is_scored
from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
)
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.domain.carousel_files import (
    CarouselFiles,
    carousel_files,
    misses_files,
)
from rag_backend.domain.constants.blog_generation import LANGUAGE_PT
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_RUN_IN_PROGRESS,
    CONFLICT_CODE_SLIDE_DRAFT_CHANGED,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_STATUS_IN_PROGRESS,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.domain.models.slide_look import Signature
from rag_backend.domain.slide_fonts import (
    CODE_FONTS_UNREACHABLE,
    FontsUnreachableError,
)
from rag_backend.modules.autopilot.public import (
    AutopilotBootstrapDeps,
    bootstrap_module,
)
from rag_backend.modules.generation_queue.public import StepRuns, step_runs
from rag_backend.modules.slide_editor.public import (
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
    files: CarouselFiles
    texts_final: bool
    on_instagram: bool
    runs: StepRuns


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
    def in_progress(self) -> bool:
        """Whether a step runs or waits in the line now."""
        stored = str(self.deck.source.state.get(_PHASE_STATUS) or "")
        return PHASE_STATUS_IN_PROGRESS in {self.mark.phase_status, stored}

    @property
    def running(self) -> bool:
        """Whether a run may write the slides again now.

        One that goes from the approved texts to their pictures does not: the slides can
        be edited meanwhile.
        """
        return self.in_progress and not keeps_texts(self.deck, self.mark.runs)

    def refuse_while_busy(self) -> None:
        """Refuse a change while the slides may be rewritten."""
        if self.running:
            raise CarouselConflictError(
                CarouselConflict.for_code(CONFLICT_CODE_RUN_IN_PROGRESS)
            )

    async def hold(self) -> None:
        """Keep the carousel as this request read it until the caller commits.

        A run that started meanwhile and may write the slides, or slides changed
        meanwhile, refuse the change: the draft would belong to slides that are no
        longer there. A step that only went on to the pictures refuses nothing.
        """
        project_id = str(self.deck.project.id)
        status_now, version_now = await hold_carousel(self.db, project_id)
        started = status_now == PHASE_STATUS_IN_PROGRESS != self.mark.phase_status
        if version_now == self.mark.lock_version and not started:
            return
        deck = await self._deck_now()
        runs = await step_runs(self.db, project_id)
        if status_now == PHASE_STATUS_IN_PROGRESS and not (
            deck and keeps_texts(deck, runs)
        ):
            raise CarouselConflictError(
                CarouselConflict.for_code(CONFLICT_CODE_RUN_IN_PROGRESS)
            )
        if deck is None or deck.current.based_on != self.deck.current.based_on:
            raise DraftChangedError

    async def _deck_now(self) -> EditorDeck | None:
        """The slides before the final review as they are now; None after it."""
        if self.deck.finished:
            return None
        engine = build_editorial_workflow_service(self.request)
        state = await engine.get_workflow_state(str(self.deck.project.id)) or {}
        try:
            deck = open_deck(replace(self.deck.source, state=dict(state)))
        except EditorRefusalError:
            return None
        return None if deck.finished else deck


def keeps_texts(deck: EditorDeck, runs: StepRuns) -> bool:
    """Whether the run of now leaves the texts of ``deck`` to be edited.

    The approval of the pictures ends the step, so nothing is edited after it.
    """
    if deck.stage is EditorStage.PICTURES:
        return not runs.approves_pictures
    return (
        runs.keeps_texts and deck.stage is EditorStage.REVIEW and deck.texts_are_written
    )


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
    except FontsUnreachableError as exc:
        raise _refusal(CODE_FONTS_UNREACHABLE, None, ()) from exc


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


async def _is_posted(db: AsyncSession, project_id: str) -> bool:
    module = bootstrap_module(AutopilotBootstrapDeps(session=db))
    return (await module.instagram_status(project_id)).ig_post_id is not None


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
        files_pending=row.needs_republish_since is not None or misses_files(row),
        files=carousel_files(row.status, row.needs_republish_since),
        texts_final=texts_final,
        on_instagram=await _is_posted(db, str(project_id)),
        runs=await step_runs(db, str(project_id)),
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


def _signature(project: CarouselProject) -> SignatureResponse:
    own = slide_identity(project, Signature())
    drawn = drawn_template(project) != TEMPLATE_ETIQUETA
    return SignatureResponse(
        name=own.name,
        handle=own.handle,
        website=(own.website or "") if drawn else None,
        photo=own.avatar_src is not None,
    )


def editor_response(
    editor: OpenEditor, draft: OpenDraft, pictures: SlidePicturesResponse | None
) -> SlideEditorResponse:
    """Everything the page shows around the drawing."""
    deck, limits = editor.deck, text_limits(editor.deck)
    types = [str(record.get(_SLIDE_TYPE) or "") for record in deck.records]
    changed = changed_slides(deck.current.slides, draft.slides)
    published: dict[int, dict[str, str]] = {}
    if editor.mark.texts_final:
        published = {
            own.index: dict(own.texts.get(LANGUAGE_PT) or {})
            for own in deck.current.slides
        }
    return SlideEditorResponse(
        revision=draft.token.revision,
        based_on=draft.token.based_on,
        saved_at=draft.saved_at,
        title=deck.project.title or deck.project.topic,
        stage=deck.stage,
        languages=list(deck.languages),
        running=editor.running,
        pictures=pictures,
        changed=bool(changed),
        files_pending=editor.mark.files_pending,
        files=editor.mark.files if deck.finished else None,
        texts_final=editor.mark.texts_final,
        on_instagram=editor.mark.on_instagram,
        fonts=FontResponse.offered(),
        icons=IconResponse.offered(),
        signature=_signature(deck.project),
        slides=[
            EditorSlideResponse.model_validate({
                **SlideWorkResponse.values(slide),
                _SLIDE_TYPE: slide_type,
                "limits": _limits(limits[slide.index]),
                "changed": slide.index in changed,
                "published": published.get(slide.index, {}),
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
    "keeps_texts",
    "named_refusals",
]
