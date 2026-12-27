"""The company lines on ``generation_runs``: who waits, who was served, the numbers.

The company of a run is the business profile of its carousel; a run with none, or
without a carousel yet, belongs to the owner's studio. A company counts as served
when a phase of its work ran: a drive that only looked and went back to wait did not
use its turn.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import DEFAULT_BUSINESS_PROFILE_KEY
from rag_backend.modules.generation_queue.constants import (
    DISPATCH_INTERVAL_SECONDS,
    KIND_AUTOPILOT_DRIVE,
    KIND_WORKFLOW_RESUME,
    LINE_SERVED_DAYS,
    PAYLOAD_LINE,
    STATUS_QUEUED,
    STATUS_RUNNING,
    WAITING_STATUSES,
)
from rag_backend.modules.generation_queue.domain.clock import UTC_CLOCK
from rag_backend.modules.generation_queue.domain.line import WaitingJob, line_of
from rag_backend.modules.generation_queue.domain.ports import Clock
from rag_backend.modules.generation_queue.domain.priority import priority_of
from rag_backend.modules.generation_queue.domain.seats import Seat
from rag_backend.modules.generation_queue.infrastructure.models import (
    CarouselGenerationEventModel,
    GenerationRunModel,
)
from rag_backend.modules.generation_queue.infrastructure.repository import (
    payload_with,
)

_C = CarouselProjectModel
_E = CarouselGenerationEventModel
_G = GenerationRunModel


class SqlGenerationLines:
    """Implements ``GenerationLines`` on its own sessions."""

    def __init__(
        self, sessions: async_sessionmaker[AsyncSession], clock: Clock = UTC_CLOCK
    ) -> None:
        self._sessions = sessions
        self._clock = clock

    async def waiting(self) -> list[WaitingJob]:
        """Every run that is queued or waits for a retry, oldest first."""
        soon = self._clock.now() + timedelta(seconds=DISPATCH_INTERVAL_SECONDS)
        async with self._sessions() as session:
            result = await session.execute(
                select(_G, _C.business_profile_key)
                .outerjoin(_C, _C.id == _G.carousel_project_id)
                .where(_G.status.in_(WAITING_STATUSES))
                .order_by(_G.created_at)
            )
            return [
                _waiting_job(run, key or DEFAULT_BUSINESS_PROFILE_KEY, soon)
                for run, key in result.all()
            ]

    async def served(self) -> dict[str, datetime]:
        """The latest phase event of each company; now while its work runs."""
        since = self._clock.now() - timedelta(days=LINE_SERVED_DAYS)
        async with self._sessions() as session:
            result = await session.execute(
                select(_C.business_profile_key, func.max(_E.occurred_at))
                .join(_C, _C.id == _E.carousel_project_id)
                .where(_E.occurred_at >= since, _E.phase.is_not(None))
                .group_by(_C.business_profile_key)
            )
            running = await session.scalars(
                select(_C.business_profile_key)
                .select_from(_G)
                .outerjoin(_C, _C.id == _G.carousel_project_id)
                .where(_G.status == STATUS_RUNNING)
            )
            now = self._clock.now()
            moments = [(key, _aware(moment)) for key, moment in result.all()]
            moments += [(key, now) for key in running.all()]
        latest: dict[str, datetime] = {}
        for key, moment in moments:
            company = key or DEFAULT_BUSINESS_PROFILE_KEY
            latest[company] = max(moment, latest.get(company, moment))
        return latest

    async def seat(self, run_id: UUID) -> Seat:
        """The company of the run and whether it is automatic."""
        async with self._sessions() as session:
            row = (
                await session.execute(
                    select(_G.kind, _C.business_profile_key)
                    .outerjoin(_C, _C.id == _G.carousel_project_id)
                    .where(_G.id == run_id)
                )
            ).one_or_none()
        kind, key = row if row is not None else (None, None)
        return Seat(
            company=key or DEFAULT_BUSINESS_PROFILE_KEY,
            automatic=kind == KIND_AUTOPILOT_DRIVE,
        )

    async def save(self, places: Mapping[UUID, int]) -> None:
        """Store the numbers; a run that started in the meantime keeps its own."""
        async with self._sessions() as session:
            dialect = session.get_bind().dialect.name
            for run_id, number in places.items():
                await session.execute(
                    update(_G)
                    .where(_G.id == run_id, _G.status.in_(WAITING_STATUSES))
                    .values(payload=payload_with(dialect, PAYLOAD_LINE, number))
                )
            await session.commit()


@dataclass(frozen=True, kw_only=True)
class RunTurn:
    """Whether a carousel's step waits for its turn, and since when it runs.

    ``action`` is the decision that asked for the step.
    """

    action: str | None = None
    ahead: int | None = None
    started_at: datetime | None = None


async def run_turn(session: AsyncSession, project_id: str) -> RunTurn:
    """The turn of the carousel's active step; empty when it has none.

    ``ahead`` counts running work too, but not work that may not run yet. It is set
    only before the first start: a step waiting for a retry has had its turn.
    """
    mine = await session.scalar(
        select(_G)
        .where(
            _G.carousel_project_id == project_id,
            _G.kind == KIND_WORKFLOW_RESUME,
            _G.status.in_((*WAITING_STATUSES, STATUS_RUNNING)),
        )
        .order_by(_G.created_at.desc())
        .limit(1)
    )
    if mine is None:
        return RunTurn()
    asked = (mine.payload or {}).get("action")
    action = asked if isinstance(asked, str) else None
    if mine.status != STATUS_QUEUED:
        return RunTurn(action=action, started_at=mine.started_at)
    now = UTC_CLOCK.now()
    others = await session.scalars(
        select(_G).where(
            _G.status.in_((*WAITING_STATUSES, STATUS_RUNNING)),
            _G.id != mine.id,
            or_(_G.next_attempt_at.is_(None), _G.next_attempt_at <= now),
        )
    )
    ahead = sum(_before(other, mine) for other in others.all())
    return RunTurn(action=action, ahead=ahead)


def _before(other: GenerationRunModel, mine: GenerationRunModel) -> bool:
    if other.status == STATUS_RUNNING:
        return True
    return _place(other) < _place(mine)


def _place(run: GenerationRunModel) -> tuple[int, int, datetime]:
    return (
        -line_of(run.payload or {}),
        -priority_of(run.payload or {}),
        _aware(run.created_at),
    )


def _waiting_job(run: GenerationRunModel, company: str, soon: datetime) -> WaitingJob:
    payload = run.payload or {}
    return WaitingJob(
        run_id=run.id,
        job_id=run.pgq_job_id,
        company=company,
        line=line_of(payload),
        priority=priority_of(payload),
        by_person=run.kind == KIND_WORKFLOW_RESUME,
        ready=run.next_attempt_at is None or _aware(run.next_attempt_at) <= soon,
    )


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


__all__ = ["RunTurn", "SqlGenerationLines", "run_turn"]
