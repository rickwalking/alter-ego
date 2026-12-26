"""Server-guaranteed republish sweeper for edited carousels.

Runs in the workflow-workers tick AFTER the drift reconciler (pinned ordering).
A post-completion slide edit stamps ``needs_republish_since`` in the same
transaction as the slide write and the client triggers the republish for fast
feedback — but a browser closed between the edit 200 and the republish call would
otherwise leave corrected text with a stale public PDF (the 66014ba3 incident
reskinned; cold-critic r6). This watchdog closes that gap: it republishes any
completed project whose marker is older than a few minutes and clears the marker
on success. Fresh edits are already cleared by the client's own republish, so
only abandoned edits reach the sweep.

A concurrent client republish holds the shared advisory lock; the republish call
raises ``build_in_progress`` in that window, which the sweep swallows (the client
is already rebuilding) and retries on a later tick.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_slide_edit import (
    LOG_EVENT_REPUBLISH_COVER_REFUSED,
    LOG_EVENT_REPUBLISH_FAILED,
    LOG_EVENT_REPUBLISH_PROFILE_REFUSED,
    LOG_EVENT_REPUBLISH_SWEPT,
    REPUBLISH_RETRY_SECONDS,
)
from rag_backend.domain.constants.cover_review_switch import (
    ERR_COVER_CHANGE_REQUIRES_REVIEW,
)
from rag_backend.domain.models.carousel import CarouselStatus
from rag_backend.domain.models.carousel_conflict import CarouselConflictError
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import (
    CarouselProfileError,
    carousel_profile,
)

logger = structlog.get_logger()


def _as_utc(value: datetime) -> datetime:
    """Normalize naive timestamps (SQLite) to aware UTC for comparisons."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


@dataclass(frozen=True)
class CarouselRepublishSweeperConfig:
    """Sweep threshold (from Settings at the composition root)."""

    min_age_seconds: int


@dataclass(frozen=True)
class _Failure:
    """The version whose files could not be made, and when to try it again."""

    version: int
    retry_at: datetime


class CarouselRepublishSweeperRepository:
    """ORM-backed implementation of :class:`CarouselRepublishSweeper`."""

    def __init__(self, config: CarouselRepublishSweeperConfig) -> None:
        self._config = config
        self._refused: dict[str, int] = {}
        self._failed: dict[str, _Failure] = {}

    async def sweep(self, db: AsyncSession) -> int:
        """Republish every overdue-marked completed carousel; return the count.

        A row is logged once and skipped until its lock version moves when its
        slide-1 cover would change unreviewed on an approved or public carousel, or
        when this deployment does not serve its business profile (worker-scoped
        memory, like the stale-run reaper's counts). One whose files cannot be made is
        logged and tried again later, or at once when its version moves. The rows
        behind it still run; each finished row is committed on its own.
        """
        cutoff = datetime.now(UTC) - timedelta(seconds=self._config.min_age_seconds)
        republished = 0
        for row in await self._overdue_rows(db):
            marker = row.needs_republish_since
            if marker is None or _as_utc(marker) > cutoff:
                continue
            project_id, version = str(row.id), int(row.lock_version or 1)
            if self._waits(project_id, version):
                continue
            if _profile_refused(row):
                self._refused[project_id] = version
                continue
            republished += await self._try_row(db, project_id, version)
        return republished

    def _waits(self, project_id: str, version: int) -> bool:
        """Whether this version was refused, or failed a short time ago."""
        if self._refused.get(project_id) == version:
            return True
        failure = self._failed.get(project_id)
        return (
            failure is not None
            and failure.version == version
            and datetime.now(UTC) < failure.retry_at
        )

    async def _try_row(self, db: AsyncSession, project_id: str, version: int) -> bool:
        """Republish one row; a failure is remembered and stops no other row."""
        try:
            errors = await _republish_row(db, project_id)
            await db.commit()
        except Exception:
            await db.rollback()
            self._try_later(project_id, version)
            logger.exception(LOG_EVENT_REPUBLISH_FAILED, project_id=project_id)
            return False
        self._failed.pop(project_id, None)
        if errors is None:
            self._refused.pop(project_id, None)
        elif ERR_COVER_CHANGE_REQUIRES_REVIEW in errors:
            self._refused[project_id] = version
            logger.error(LOG_EVENT_REPUBLISH_COVER_REFUSED, project_id=project_id)
        elif errors:
            self._try_later(project_id, version)
            logger.error(
                LOG_EVENT_REPUBLISH_FAILED, project_id=project_id, errors=errors
            )
        return errors is None

    def _try_later(self, project_id: str, version: int) -> None:
        retry_at = datetime.now(UTC) + timedelta(seconds=REPUBLISH_RETRY_SECONDS)
        self._failed[project_id] = _Failure(version, retry_at)

    @staticmethod
    async def _overdue_rows(db: AsyncSession) -> list[CarouselProjectModel]:
        """The marked rows, detached: a later rollback must not empty them."""
        result = await db.execute(
            select(CarouselProjectModel).where(
                CarouselProjectModel.needs_republish_since.is_not(None),
                CarouselProjectModel.status == CarouselStatus.COMPLETED.value,
            )
        )
        rows = list(result.scalars().all())
        for row in rows:
            db.expunge(row)
        return rows


def _profile_refused(row: CarouselProjectModel) -> bool:
    """True, and logged, when this deployment may not publish the carousel."""
    try:
        carousel_profile(row)
    except CarouselProfileError as exc:
        logger.warning(
            LOG_EVENT_REPUBLISH_PROFILE_REFUSED, project_id=str(row.id), code=exc.code
        )
        return True
    return False


async def _republish_row(db: AsyncSession, project_id: str) -> tuple[str, ...] | None:
    """Republish one marked project + clear the marker; None on success.

    Otherwise the errors. A conflict has none: a client republish holds the lock, so
    the row is tried again at the next tick.
    """
    from rag_backend.application.services.carousel.carousel_republish import (
        republish_completed_carousel,
    )
    from rag_backend.modules.editorial.public import CarouselProjectWriteOwner

    rendered_from = datetime.now(UTC)
    try:
        result = await republish_completed_carousel(db, project_id)
    except CarouselConflictError:
        return ()
    if not result.completed:
        return result.errors
    await CarouselProjectWriteOwner(db).clear_needs_republish(project_id, rendered_from)
    logger.info(LOG_EVENT_REPUBLISH_SWEPT, project_id=project_id)
    return None


__all__ = [
    "CarouselRepublishSweeperConfig",
    "CarouselRepublishSweeperRepository",
]
