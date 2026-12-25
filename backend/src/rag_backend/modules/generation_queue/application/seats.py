"""The places of the worker: which picked job may start beside those in progress.

PgQueuer limits how many jobs run at once, not which. A job that may not start is put
back untouched, and is due again as soon as a place is free. The state lives in this
process: there is one worker. With one place nothing is checked.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Protocol
from uuid import UUID

import structlog

from rag_backend.modules.generation_queue.constants import LOG_SEAT_WAKE_FAILED
from rag_backend.modules.generation_queue.domain.seats import Seat, may_sit

logger = structlog.get_logger()


class SeatSource(Protocol):
    """Reads what a run would occupy."""

    async def seat(self, run_id: UUID) -> Seat:
        """The company of the run and whether it is automatic."""
        ...


class JobWaker(Protocol):
    """Makes jobs due that were put back."""

    async def wake(self, job_ids: Sequence[int]) -> None:
        """Let these waiting jobs be picked now."""
        ...


class Seats:
    """Admits a job when its company, and automatic work, have no job in progress."""

    def __init__(self, places: int, source: SeatSource, waker: JobWaker) -> None:
        self._places = places
        self._source = source
        self._waker = waker
        self._taken: list[Seat] = []
        self._put_back: set[int] = set()

    @asynccontextmanager
    async def take(self, job_id: int, run_id: UUID) -> AsyncIterator[bool]:
        """Yield whether the job may start; its place is free again after the block."""
        if self._places == 1:
            yield True
            return
        seat = await self._source.seat(run_id)
        if not may_sit(seat, self._taken):
            self._put_back.add(job_id)
            yield False
            return
        self._taken.append(seat)
        try:
            yield True
        finally:
            self._taken.remove(seat)
            await self._wake()

    async def _wake(self) -> None:
        jobs, self._put_back = sorted(self._put_back), set()
        if not jobs:
            return
        try:
            await self._waker.wake(jobs)
        except Exception as exc:
            logger.warning(LOG_SEAT_WAKE_FAILED, error_type=type(exc).__name__)


__all__ = ["JobWaker", "SeatSource", "Seats"]
