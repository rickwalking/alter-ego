"""Which job may start beside those in progress.

Feature: backend/tests/features/two_carousels_at_once_ae0701.feature
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from rag_backend.modules.generation_queue.application.seats import Seats
from rag_backend.modules.generation_queue.domain.seats import Seat, may_sit
from tests.unit.modules.generation_queue.seat_fakes import (
    FakeSeatSource,
    FakeWaker,
    one_place,
)

OWNER_AUTOMATIC = Seat(company="pedro", automatic=True)
OWNER_APPROVED = Seat(company="pedro", automatic=False)
ACME_AUTOMATIC = Seat(company="acme", automatic=True)
ACME_APPROVED = Seat(company="acme", automatic=False)


@pytest.mark.parametrize(
    ("seat", "taken", "allowed"),
    [
        (OWNER_AUTOMATIC, [], True),
        (ACME_APPROVED, [OWNER_AUTOMATIC], True),
        (OWNER_AUTOMATIC, [ACME_APPROVED], True),
        (OWNER_APPROVED, [OWNER_AUTOMATIC], False),
        (ACME_APPROVED, [ACME_APPROVED], False),
    ],
)
def test_who_may_sit_together(seat: Seat, taken: list[Seat], *, allowed: bool) -> None:
    """Scenario: One company never takes both places"""
    assert may_sit(seat, taken) is allowed


async def test_automatic_work_never_takes_both_places() -> None:
    """Scenario: Automatic work never takes both places"""
    owner, acme = uuid4(), uuid4()
    source = FakeSeatSource({owner: OWNER_AUTOMATIC, acme: ACME_AUTOMATIC})
    seats = Seats(2, source, FakeWaker())
    async with seats.take(1, owner), seats.take(2, acme) as beside:
        assert not beside


async def test_a_job_put_back_is_woken_when_a_place_is_free() -> None:
    """Scenario: A job that was put back runs as soon as a place is free"""
    first, second = uuid4(), uuid4()
    waker = FakeWaker()
    source = FakeSeatSource({first: ACME_APPROVED, second: ACME_APPROVED})
    seats = Seats(2, source, waker)
    async with seats.take(1, first) as seated:
        assert seated
        async with seats.take(2, second) as beside:
            assert not beside
        assert waker.woken == []
    assert waker.woken == [[2]]
    async with seats.take(2, second) as again:
        assert again
    assert waker.woken == [[2]]


async def test_a_failed_job_frees_its_place() -> None:
    """Scenario: A job that was put back runs as soon as a place is free"""
    run = uuid4()
    seats = Seats(2, FakeSeatSource({run: ACME_APPROVED}), FakeWaker())
    with pytest.raises(RuntimeError):
        async with seats.take(1, run):
            raise RuntimeError
    async with seats.take(1, run) as seated:
        assert seated


async def test_a_failed_wake_does_not_fail_the_job() -> None:
    """Scenario: Work goes on when the jobs cannot be woken"""
    first, second = uuid4(), uuid4()
    source = FakeSeatSource({first: ACME_APPROVED, second: ACME_APPROVED})
    seats = Seats(2, source, FakeWaker(broken=True))
    async with seats.take(1, first), seats.take(2, second) as beside:
        assert not beside
    async with seats.take(2, second) as seated:
        assert seated


async def test_one_place_checks_nothing() -> None:
    """Scenario: One place works as before"""
    async with one_place().take(1, uuid4()) as seated:
        assert seated
