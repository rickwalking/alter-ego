"""Single write owner for the workflow-owned ``carousel_projects`` fields.

Per the field-ownership map (§5.1) every *workflow-owned* (WO) column of
the legacy ``carousel_projects`` row has exactly one write owner. This module is
that owner — the legacy single-writer adapter: it is the **sole** place that
directly mutates the WO ORM columns (``status``, ``error_message``,
``current_phase``, ``phase_status``, ``workflow_status``,
``assigned_reviewer_id`` + the workflow-synced distribution copy) and the
**sole** caller of the ``lock_version`` resume compare-and-swap.

It is the write side of the legacy-carousel ACL — it lives in the editorial
module's infrastructure layer (alongside the ``LegacyCarouselAcl``) and
is exposed upward only through the editorial module's public facade. No editorial
routes are added in this phase. All other workflow writers (the
start/resume routes via the editorial workflow service, the editorial workflow
service phase sync, the background resume runner) route their WO writes through
this owner (via the facade), which commits through the platform Unit of Work
(``SqlAlchemyUnitOfWork``) — the single committer (ADR-0009 §9).

Behavior-preserving: the WO column values written here are byte-identical to the
legacy scattered writers; only the *ownership* and the *commit boundary* are
consolidated. The ``lock_version`` resume bump delegates unchanged to
:meth:`OptimisticLockService.bump_carousel_version` (the byte-identical resume
CAS), so its expected-version contract and its pairing with the
artifact-activation CAS (which keeps writing its own bump) are untouched.

The checkpoint sync copies workflow-state keys onto the legacy row. ``caption``,
``linkedin_post_pt`` and ``linkedin_post_en`` are not synced: their canonical home is
``blog_posts.distribution``, written by the carousel-blog dual-write, and syncing them
would let a resumed ``AsyncPostgresSaver`` checkpoint resurrect embedded-column writes.
Only ``blog_markdown`` stays synced; its canonical home is the carousel-origin
``blog_posts`` row written by the same dual-write.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.application.services.optimistic_lock_service import (
    CarouselVersionBumpParams,
    OptimisticLockService,
)
from rag_backend.domain.constants.carousel_workflow import (
    CAROUSEL_EDITORIAL_WORKFLOW_STATUS_DRAFT,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.platform.database import SqlAlchemyUnitOfWork

_DISTRIBUTION_SYNC_FIELDS: tuple[tuple[str, str], ...] = (
    ("blog_markdown", "blog_markdown"),
)


@dataclass(frozen=True, kw_only=True)
class RetryRow:
    """The carousel fields an owner Retry decides on, read under the row lock."""

    project_id: str
    owner_id: str | None
    assigned_reviewer_id: str | None
    topic: str
    current_phase: str
    phase_status: str
    status: str
    workflow_status: str
    lock_version: int


class CarouselProjectWriteOwner:
    """Sole writer of the workflow-owned ``carousel_projects`` fields.

    Wraps the request-scoped session via the platform Unit of Work so the owner
    is also the single committer for the WO writes it stages. Mutation helpers
    only ``flush`` (staging the WO columns inside the open transaction); callers
    that previously called ``db.commit()`` for those fields now call
    :meth:`commit` (the UoW), keeping exactly one transaction owner per request.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._uow = SqlAlchemyUnitOfWork(session)

    async def commit(self) -> None:
        """Commit the WO writes staged in the request's transaction (UoW)."""
        await self._uow.commit()

    async def assign_reviewer(self, project_id: str, reviewer_id: str) -> None:
        """Stamp the workflow-owned ``assigned_reviewer_id`` (flush only)."""
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.assigned_reviewer_id = reviewer_id
        await self._session.flush()

    async def sync_phase(
        self,
        project_id: str,
        state: CarouselWorkflowState,
    ) -> None:
        """Sync the WO phase columns from workflow state for the Kanban board.

        Byte-identical to the legacy ``_sync_project_phase`` body: only ``flush``
        (the commit is owned by the caller via :meth:`commit`).
        """
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.current_phase = str(state.get("current_phase", project.current_phase))
        project.phase_status = str(state.get("phase_status", project.phase_status))
        if str(state.get("phase_status", "")) == PHASE_STATUS_FAILED:
            project.status = CarouselStatus.FAILED.value
        raw_workflow_status = state.get("workflow_status")
        if raw_workflow_status is not None:
            project.workflow_status = str(raw_workflow_status)
        for attr, key in _DISTRIBUTION_SYNC_FIELDS:
            val = state.get(key)
            if isinstance(val, str) and val.strip():
                setattr(project, attr, val)
        await self._session.flush()

    async def set_phase_status_and_commit(
        self,
        project_id: str,
        phase_status: str,
    ) -> None:
        """Set the WO ``phase_status`` and commit (background-runner path).

        The background resume runner mutates ``phase_status`` from a separate
        session; this owner serializes that write and owns its commit so no
        runner code touches the column or commits it directly. Byte-identical to
        the legacy runner: the commit is skipped when the project is absent.
        """
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.phase_status = phase_status
        await self.commit()

    async def mark_phase_failed_and_commit(self, project_id: str, cause: str) -> None:
        """Set ``phase_status=failed`` with the safe failure cause and commit.

        ``error_message`` keeps the last failure cause; ``phase_status`` says
        whether it is current. Skipped when the project is absent.
        """
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.phase_status = PHASE_STATUS_FAILED
        project.error_message = cause
        await self.commit()

    async def mark_needs_republish(self, project_id: str) -> None:
        """Stamp the republish marker (flush only; caller commits).

        Set in the SAME transaction as the post-completion slide write so a
        corrected carousel can never lose its owed rebuild.
        """
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.needs_republish_since = datetime.now(UTC)
        await self._session.flush()

    async def begin_files(self, project_id: str) -> bool:
        """Say that the files are made now; commit. True when it had files before."""
        project = await self._session.get(
            CarouselProjectModel, project_id, with_for_update=True
        )
        if project is None:
            return False
        had_files = project.status == CarouselStatus.COMPLETED.value
        project.needs_republish_since = datetime.now(UTC)
        if not had_files:
            project.status = CarouselStatus.PENDING.value
        await self._session.commit()
        return had_files

    async def end_files(self, project_id: str, begun: datetime, *, made: bool) -> None:
        """Say how making the files ended; commit.

        Without new files, earlier ones stay owed and a carousel that never had any is
        failed. With them, a last step that had failed waits for its decision again.
        """
        project = await self._session.get(
            CarouselProjectModel,
            project_id,
            with_for_update=True,
            populate_existing=True,
        )
        if project is None:
            return
        finished = project.status == CarouselStatus.COMPLETED.value
        if not made and not finished:
            project.status = CarouselStatus.FAILED.value
        if made and project.phase_status == PHASE_STATUS_FAILED:
            approved = project.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
            project.phase_status = (
                PHASE_STATUS_APPROVED if approved else PHASE_STATUS_AWAITING_HUMAN
            )
        if (made or not finished) and _stamped_by(project.needs_republish_since, begun):
            project.needs_republish_since = None
        await self._session.commit()

    async def reopen_final_review(self, project_id: str) -> None:
        """Drop the approval: a draft waiting in final review (flush only).

        Staged in the SAME transaction as the slide-1 write that caused it, so
        no publish path ever sees the new slide 1 still approved.
        """
        project = await self._session.get(
            CarouselProjectModel, project_id, with_for_update=True
        )
        if project is None:
            return
        project.workflow_status = CAROUSEL_EDITORIAL_WORKFLOW_STATUS_DRAFT
        project.current_phase = PHASE_FINAL_REVIEW
        project.phase_status = PHASE_STATUS_AWAITING_HUMAN
        await self._session.flush()

    async def clear_needs_republish(
        self, project_id: str, rendered_from: datetime
    ) -> None:
        """Clear the republish marker if the render started after it; commit.

        Compare-and-clear: a marker stamped after ``rendered_from`` (a write that
        landed while the render ran) is kept for the next render. Commit lives
        here (not in the infrastructure/database sweeper) so the
        ddd:adapter-commit boundary holds — adapters flush, owners commit.
        """
        project = await self._session.get(
            CarouselProjectModel,
            project_id,
            with_for_update=True,
            populate_existing=True,
        )
        if project is not None and _stamped_by(
            project.needs_republish_since, rendered_from
        ):
            project.needs_republish_since = None
        await self._session.commit()

    async def lock_for_retry(self, project_id: str) -> RetryRow | None:
        """Lock the carousel row ``FOR UPDATE`` and read what a Retry decides on.

        A select, not an UPDATE: a second Retry waits on the lock, then reads
        the first one's ``in_progress``. None when the carousel is missing.
        """
        project = await self._session.get(
            CarouselProjectModel,
            project_id,
            with_for_update=True,
            populate_existing=True,
        )
        if project is None:
            return None
        return _retry_row(project)

    async def restore_active_status(self, project_id: str, status: str) -> None:
        """Set the carousel ``status`` a Retry brings back (flush only)."""
        project = await self._session.get(CarouselProjectModel, project_id)
        if project is None:
            return
        project.status = status
        await self._session.flush()

    async def bump_resume_lock_version(
        self,
        project_id: str,
        expected_version: int | None,
    ) -> int:
        """Run the resume ``lock_version`` compare-and-swap (flush only).

        Delegates UNCHANGED to ``OptimisticLockService.bump_carousel_version`` —
        the byte-identical resume CAS — so its expected-version contract and its
        pairing with the artifact-activation CAS (which keeps its own bump) are
        preserved exactly. The commit is owned by the caller via :meth:`commit`.
        """
        return await OptimisticLockService().bump_carousel_version(
            self._session,
            CarouselVersionBumpParams(
                project_id=project_id,
                expected_version=expected_version,
            ),
        )


__all__ = ["CarouselProjectWriteOwner", "RetryRow"]


def _retry_row(project: CarouselProjectModel) -> RetryRow:
    return RetryRow(
        project_id=str(project.id),
        owner_id=str(project.owner_id) if project.owner_id else None,
        assigned_reviewer_id=project.assigned_reviewer_id,
        topic=str(project.topic or ""),
        current_phase=str(project.current_phase or ""),
        phase_status=str(project.phase_status or ""),
        status=str(project.status or ""),
        workflow_status=str(project.workflow_status or ""),
        lock_version=int(project.lock_version or 1),
    )


def _stamped_by(marker: datetime | None, rendered_from: datetime) -> bool:
    """True when a set marker predates the render (SQLite reads it back naive)."""
    if marker is None:
        return False
    if marker.tzinfo is None:
        marker = marker.replace(tzinfo=UTC)
    return marker <= rendered_from
