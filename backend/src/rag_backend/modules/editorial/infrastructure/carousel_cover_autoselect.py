"""The editorial side of using a generated cover on slide 1.

``EditorialAutoCoverStore`` gives the selector fresh reads (one session per
call, so a poll never sees a cached row) and the write: the generated asset
as an ``ai_image`` ``slide_cover`` by a conditional update of that one column
under the project lock and the lock-version CAS. The owner-choice check is
repeated on the write's own read, right before the CAS.

``selecting_cover_task`` is the background run of every generation, the
autopilot's and the owner's "Gerar capa com Grok": only a ``succeeded`` run is
followed by the selection; a failed one leaves slide 1 alone.

The ORM, repositories and the carousel services are imported lazily (the
editorial facade loads while the ORM registry is still initialising).
"""

from __future__ import annotations

import typing
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from uuid import UUID

import structlog
from sqlalchemy import CursorResult, Text, cast, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_autoselect import (
    AutoCoverSelection,
    AutoCoverSelector,
    AutoCoverWrite,
    CoverBaseline,
    ProjectAtVersion,
    choice_refusal,
    cover_baseline,
)
from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
)
from rag_backend.domain.constants.cover_autoselect import (
    LOG_COVER_AUTO_SELECT,
    OUTCOME_AUTO_SELECT_CRASHED,
    REASON_AUTO_SELECT_ASSET_GONE,
    REASON_AUTO_SELECT_MANUAL_CHOICE,
    REASON_AUTO_SELECT_NO_PROJECT,
)
from rag_backend.domain.constants.slide_cover import COVER_KIND_AI_IMAGE
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.domain.models.slide_cover import SlideCover, slide_cover_row
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
    cover_generation_task,
)

if typing.TYPE_CHECKING:
    from rag_backend.application.services.carousel.cover_generation import (
        CoverGenerationRun,
    )

logger = structlog.get_logger(__name__)

SessionFactory = Callable[[], AsyncSession]
_JSON_NULL = "null"


class EditorialAutoCoverStore:
    """``AutoCoverStore`` with a fresh session per call."""

    def __init__(self, sessions: SessionFactory) -> None:
        self._sessions = sessions

    async def result_asset(self, generation_id: UUID) -> UUID | None:
        """The stored result of a succeeded generation, else None."""
        from rag_backend.modules.editorial.infrastructure.cover_generations import (
            SqlCoverGenerationRepository,
        )

        async with self._sessions() as session:
            generation = await SqlCoverGenerationRepository(session).get(generation_id)
        if generation is None:
            return None
        if generation.status is not CoverGenerationStatus.SUCCEEDED:
            return None
        return generation.result_asset_id

    async def load(self, project_id: str) -> ProjectAtVersion | None:
        """The committed project, its lock version and its approval."""
        from rag_backend.modules.editorial.infrastructure import (
            CarouselProjectWriteOwner,
            LegacyCarouselAcl,
        )

        async with self._sessions() as session:
            acl = LegacyCarouselAcl(session, CarouselProjectWriteOwner(session))
            view = await acl.load_editorial(project_id)
        if view is None:
            return None
        return ProjectAtVersion(
            project=view.project.project,
            lock_version=view.lock_version,
            workflow_status=view.project.workflow.workflow_status,
        )

    async def write(self, command: AutoCoverWrite) -> str:
        """Stage and store the cover under the CAS; no re-render."""
        async with self._sessions() as session:
            return await _write(session, command)


async def _write(session: AsyncSession, command: AutoCoverWrite) -> str:
    """Re-check, stage, then the locked conditional write."""
    from rag_backend.modules.editorial.infrastructure.carousel_automation import (
        CarouselAutomationAcl,
    )

    project = await CarouselAutomationAcl(session).load_project(command.project_id)
    if project is None:
        return REASON_AUTO_SELECT_NO_PROJECT
    refusal = choice_refusal(project, command.baseline, command.asset_id)
    if refusal is not None:
        return refusal
    asset = await _generated_asset(session, command)
    if asset is None:
        return REASON_AUTO_SELECT_ASSET_GONE
    cover = SlideCover(
        asset_id=asset.id, kind=COVER_KIND_AI_IMAGE, staged_path=asset.relative_path
    )
    return await store_cover_if_unchanged(
        session,
        CoverAtBaseline(
            project=project,
            cover=cover,
            expected_version=command.expected_version,
            baseline=command.baseline,
        ),
    )


async def store_cover_if_unchanged(
    session: AsyncSession, choice: CoverAtBaseline
) -> str:
    """Stage the cover, then store it unless slide 1 moved since the baseline."""
    if not await _stage(session, choice):
        return REASON_AUTO_SELECT_ASSET_GONE
    return await _locked_store(session, choice)


async def _stage(session: AsyncSession, choice: CoverAtBaseline) -> bool:
    """Copy the cover where the slides render (nothing is persisted)."""
    from rag_backend.modules.editorial.infrastructure.carousel_cover import (
        stage_slide_cover,
    )

    covered = replace(choice.project, slide_cover=choice.cover)
    return await stage_slide_cover(session, covered)


@dataclass(frozen=True, kw_only=True)
class CoverAtBaseline:
    """A cover for a carousel, and what the carousel was when it was chosen."""

    project: CarouselProject
    cover: SlideCover
    expected_version: int
    baseline: CoverBaseline


async def _locked_store(session: AsyncSession, choice: CoverAtBaseline) -> str:
    """Project lock + the unchanged lock-version CAS, then the conditional write.

    A held lock or a moved version is ``conflict``; a cover field that moved
    since the baseline (an owner write that takes no lock) is
    ``manual_choice`` and the CAS bump is rolled back with it.
    """
    from rag_backend.application.services.carousel.owner_autofix_lock import (
        AutofixConflictError,
        LockedWrite,
        write_locked,
    )

    target = LockedWrite(
        project_id=str(choice.project.id),
        expected_version=choice.expected_version,
    )
    try:
        stored = await write_locked(
            session, target, lambda: _store_if_unchanged(session, choice)
        )
    except AutofixConflictError:
        return AUTOFIX_STATUS_CONFLICT
    return AUTOFIX_STATUS_FIXED if stored else REASON_AUTO_SELECT_MANUAL_CHOICE


async def _store_if_unchanged(session: AsyncSession, choice: CoverAtBaseline) -> bool:
    """Set only ``slide_cover``, only while both cover fields match the baseline.

    ``hook_asset_id`` is never written. The match is evaluated by the database
    on the committed row, so an owner write that landed after the re-check is
    never overwritten.
    """
    from rag_backend.infrastructure.database.models.carousel import (
        CarouselProjectModel as Row,
    )

    hook = choice.baseline.hook_asset_id
    result = await session.execute(
        update(Row)
        .where(
            Row.id == str(choice.project.id),
            or_(Row.slide_cover.is_(None), cast(Row.slide_cover, Text) == _JSON_NULL),
            Row.hook_asset_id.is_not_distinct_from(str(hook) if hook else None),
        )
        .values(slide_cover=slide_cover_row(choice.cover))
        .execution_options(synchronize_session=False)
    )
    if typing.cast("CursorResult[object]", result).rowcount != 1:
        await session.rollback()
        return False
    await session.commit()
    return True


async def _generated_asset(
    session: AsyncSession, command: AutoCoverWrite
) -> CarouselCreatorAsset | None:
    """The carousel's generated cover ``asset_id`` whose file still exists."""
    from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
        EditorialGeneratedCovers,
    )

    covers = await EditorialGeneratedCovers(session).covers(command.project_id)
    return next((asset for asset in covers if asset.id == command.asset_id), None)


def auto_cover_selector() -> AutoCoverSelector:
    """The selector over the process session maker."""
    from rag_backend.infrastructure.database.config import get_session_maker

    return AutoCoverSelector(EditorialAutoCoverStore(get_session_maker()))


async def _select(selection: AutoCoverSelection) -> None:
    """Run the selection; a crash is logged and never escapes the task."""
    try:
        await auto_cover_selector().select(selection)
    except Exception:
        logger.exception(
            LOG_COVER_AUTO_SELECT,
            outcome=OUTCOME_AUTO_SELECT_CRASHED,
            project_id=selection.project_id,
            generation_id=str(selection.generation_id),
        )


def with_cover_selection(
    generate: Callable[[], Awaitable[CoverGenerationStatus]],
    selection: AutoCoverSelection,
) -> Callable[[], Awaitable[CoverGenerationStatus]]:
    """``generate``, then the selection only when it ``succeeded``.

    A restart or a deploy while the selection waits loses it: the cover then
    stays a picker option.
    """

    async def _execute() -> CoverGenerationStatus:
        status = await generate()
        if status is CoverGenerationStatus.SUCCEEDED:
            await _select(selection)
        return status

    return _execute


def selecting_cover_task(
    wiring: CoverRunWiring, run: CoverGenerationRun, project: CarouselProject
) -> Callable[[], Awaitable[CoverGenerationStatus]]:
    """The run of ``run``, then the slide-1 selection.

    The baseline is slide 1's cover as ``project`` has it now, at scheduling,
    so a cover already chosen, or any change the owner makes while the job
    runs, wins over the generated one.
    """
    selection = AutoCoverSelection(
        project_id=str(project.id),
        generation_id=run.generation.id,
        baseline=cover_baseline(project),
    )
    return with_cover_selection(cover_generation_task(wiring, run), selection)


__all__ = [
    "CoverAtBaseline",
    "EditorialAutoCoverStore",
    "auto_cover_selector",
    "selecting_cover_task",
    "store_cover_if_unchanged",
    "with_cover_selection",
]
