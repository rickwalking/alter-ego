"""Fakes for the worker's places."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from rag_backend.modules.generation_queue.application.seats import Seats
from rag_backend.modules.generation_queue.domain.seats import Seat


class FakeSeatSource:
    """Knows the seat of each run it was given."""

    def __init__(self, seats: dict[UUID, Seat] | None = None) -> None:
        self.seats = seats or {}
        self.asked: list[UUID] = []

    async def seat(self, run_id: UUID) -> Seat:
        """The seat given for the run."""
        self.asked.append(run_id)
        return self.seats[run_id]


class FakeWaker:
    """Records the woken jobs."""

    def __init__(self, *, broken: bool = False) -> None:
        self.woken: list[list[int]] = []
        self._broken = broken

    async def wake(self, job_ids: Sequence[int]) -> None:
        """Record them, or fail."""
        if self._broken:
            raise ConnectionError
        self.woken.append(list(job_ids))


def one_place() -> Seats:
    """The worker with the setting at 1."""
    return Seats(1, FakeSeatSource(), FakeWaker())
