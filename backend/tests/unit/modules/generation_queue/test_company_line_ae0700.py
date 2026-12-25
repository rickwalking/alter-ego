"""The order of waiting work: companies take turns, people go first.

Feature: backend/tests/features/company_generation_lines_ae0700.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import timedelta
from uuid import UUID, uuid4

from hypothesis import given
from hypothesis import strategies as st

from rag_backend.modules.generation_queue.application.dispatcher import (
    Dispatcher,
    DispatcherDependencies,
)
from rag_backend.modules.generation_queue.constants import LINE_FIRST_PLACE
from rag_backend.modules.generation_queue.domain.line import (
    WaitingJob,
    fair_order,
    line_numbers,
    line_of,
)
from rag_backend.modules.generation_queue.domain.models import GenerationStatus
from tests.unit.modules.generation_queue.queue_fakes import (
    NOW,
    FakeActiveAutopilot,
    FakeNotices,
    FakeQueue,
    FakeStore,
    make_run,
)

OWNER, ACME = "pedro", "acme"
EARLIER = NOW - timedelta(minutes=30)


def job(job_id: int | None, company: str = OWNER, **fields: object) -> WaitingJob:
    base = WaitingJob(run_id=uuid4(), job_id=job_id, company=company)
    return replace(base, **fields)


def ids(jobs: tuple[WaitingJob, ...]) -> list[int | None]:
    return [waiting.job_id for waiting in jobs]


# Scenario: Companies take turns
def test_companies_alternate_from_the_one_served_longest_ago() -> None:
    jobs = [job(1), job(2), job(3), job(4, ACME), job(5, ACME)]
    served = {OWNER: NOW, ACME: EARLIER}
    assert ids(fair_order(jobs, served)) == [4, 1, 5, 2, 3]
    assert ids(fair_order(jobs, {OWNER: EARLIER, ACME: NOW})) == [1, 4, 2, 5, 3]


# Scenario: A new carousel does not wait behind another company's line
def test_a_company_never_served_goes_first() -> None:
    jobs = [*(job(number) for number in range(1, 6)), job(6, ACME)]
    assert ids(fair_order(jobs, {OWNER: NOW}))[0] == 6


# Scenario: A person's approval goes before automatic carousels of the same company
# Scenario: Owner recovery stays first in its company
def test_recovery_then_people_then_automatic_work() -> None:
    jobs = [job(1), job(2), job(3, by_person=True), job(4, priority=1)]
    assert ids(fair_order(jobs, {})) == [4, 3, 1, 2]


# Scenario: One company alone keeps the arrival order
def test_one_company_alone_keeps_the_arrival_order() -> None:
    jobs = [job(3), job(1), job(2)]
    assert ids(fair_order(jobs, {OWNER: NOW})) == [1, 2, 3]


# Scenario: A job waiting for a retry does not use up its company's turn
def test_a_job_that_may_not_run_yet_stands_behind_ready_ones() -> None:
    jobs = [job(1, ready=False), job(2), job(3, ACME)]
    assert ids(fair_order(jobs, {OWNER: EARLIER, ACME: NOW})) == [2, 3, 1]


@given(
    st.lists(
        st.tuples(st.sampled_from("abcd"), st.booleans(), st.booleans()), max_size=25
    )
)
def test_nobody_is_lost_and_no_company_gets_two_turns_in_a_round(
    drawn: list[tuple[str, bool, bool]],
) -> None:
    jobs = [
        job(number, company, by_person=person, ready=ready)
        for number, (company, person, ready) in enumerate(drawn)
    ]
    ordered = fair_order(jobs, {})
    assert sorted(ids(ordered)) == list(range(len(jobs)))
    companies = {waiting.company for waiting in jobs}
    first_round = [waiting.company for waiting in ordered[: len(companies)]]
    assert set(first_round) == companies


def test_the_first_leaving_moves_nobody_else() -> None:
    jobs = tuple(job(number) for number in (1, 2, 3))
    before = line_numbers(jobs)
    after = line_numbers(jobs[1:])
    assert before[jobs[2]] == LINE_FIRST_PLACE
    assert [before[waiting] for waiting in jobs[1:]] == list(after.values())


def test_a_broken_line_number_counts_as_not_placed() -> None:
    assert line_of({"line": 12}) == 12
    assert [line_of(payload) for payload in ({}, {"line": True}, {"line": "9"})] == [
        0,
        0,
        0,
    ]


@dataclass
class _Lines:
    jobs: list[WaitingJob] = field(default_factory=list)
    broken: bool = False
    saved: dict[UUID, int] = field(default_factory=dict)

    async def waiting(self) -> list[WaitingJob]:
        if self.broken:
            raise RuntimeError("no answer")
        return self.jobs

    async def served(self) -> dict[str, object]:
        return {}

    async def save(self, places: Mapping[UUID, int]) -> None:
        self.saved.update(places)


@dataclass
class _PlacingQueue(FakeQueue):
    places: dict[int, int] = field(default_factory=dict)

    async def place(self, places: Mapping[int, int]) -> None:
        self.places.update(places)


def _dispatcher(store: FakeStore, queue: FakeQueue, lines: _Lines) -> Dispatcher:
    return Dispatcher(
        DispatcherDependencies(
            store=store,
            queue=queue,
            autopilot=FakeActiveAutopilot(),
            notices=FakeNotices(),
            lines=lines,
        )
    )


async def test_every_pass_gives_the_queue_all_numbers_and_stores_the_moved() -> None:
    settled = job(1, line=LINE_FIRST_PLACE + 1)
    lines, queue = _Lines([settled, job(2)]), _PlacingQueue()
    await _dispatcher(FakeStore(), queue, lines).run_once()
    assert queue.places == {1: LINE_FIRST_PLACE + 1, 2: LINE_FIRST_PLACE}
    assert lines.saved == {lines.jobs[1].run_id: LINE_FIRST_PLACE}


# Scenario: Generation goes on when the line cannot be worked out
async def test_work_is_handed_over_when_the_line_fails() -> None:
    store, queue = FakeStore(), _PlacingQueue()
    run = store.add(make_run(status=GenerationStatus.QUEUED, pgq_job_id=None))
    report = await _dispatcher(store, queue, _Lines(broken=True)).run_once()
    assert report.dispatched == 1
    assert store.runs[run.id].pgq_job_id is not None
    assert queue.places == {}


# Scenario: Work that arrives together is handed over in turn
async def test_new_work_is_handed_over_in_the_order_of_its_turns() -> None:
    store, queue = FakeStore(), _PlacingQueue()
    runs = [
        store.add(
            make_run(status=GenerationStatus.QUEUED, pgq_job_id=None, dedupe_key=key)
        )
        for key in "abc"
    ]
    people = [False, False, True]
    lines = _Lines([
        WaitingJob(run_id=run.id, job_id=None, company=OWNER, by_person=person)
        for run, person in zip(runs, people, strict=True)
    ])
    await _dispatcher(store, queue, lines).run_once()
    given_out = sorted(runs, key=lambda run: store.runs[run.id].pgq_job_id or 0)
    assert [runs.index(run) for run in given_out] == [2, 0, 1]
    assert queue.places == {}
