"""The company lines against real PgQueuer ordering, on Postgres.

Feature: backend/tests/features/company_generation_lines_ae0700.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import asyncpg
import pytest
import pytest_asyncio
from pgqueuer.adapters.drivers.asyncpg import AsyncpgDriver
from pgqueuer.adapters.persistence.queries import Queries
from pgqueuer.domain.types import QueueEntrypoint, QueueManagerId
from pgqueuer.ports.repository import EntrypointExecutionParameter
from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from rag_backend.infrastructure.database.config import Base
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.domain.queue_position import queue_placements
from rag_backend.modules.autopilot.infrastructure.queue_control import SqlQueueControl
from rag_backend.modules.generation_queue import run_turn
from rag_backend.modules.generation_queue.application.dispatcher import (
    Dispatcher,
    DispatcherDependencies,
)
from rag_backend.modules.generation_queue.constants import ENTRYPOINT
from rag_backend.modules.generation_queue.domain.models import (
    GenerationRun,
    RetryCommand,
    WorkflowResumePayload,
    autopilot_stage,
    resume_stage,
)
from rag_backend.modules.generation_queue.infrastructure.lines import (
    SqlGenerationLines,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    CarouselGenerationEventModel,
    GenerationRunModel,
)
from rag_backend.modules.generation_queue.infrastructure.pgq_gateway import (
    PgQueuerJobQueue,
)
from rag_backend.modules.generation_queue.infrastructure.repository import (
    SqlGenerationRunStore,
)
from tests.integration.pg_schema_support import PG_URL, requires_postgres
from tests.unit.modules.generation_queue.queue_fakes import (
    FakeActiveAutopilot,
    FakeNotices,
)

pytestmark = [pytest.mark.integration, requires_postgres]

ACME = "acme"
OWNER_ROW = None
_BATCH = 20


@dataclass
class _Queue:
    queries: Queries
    sessions: async_sessionmaker[AsyncSession]

    @property
    def store(self) -> SqlGenerationRunStore:
        return SqlGenerationRunStore(self.sessions)

    async def dispatch(self) -> None:
        """One real dispatcher pass."""
        await Dispatcher(
            DispatcherDependencies(
                store=self.store,
                queue=PgQueuerJobQueue(self.queries),
                autopilot=FakeActiveAutopilot(),
                notices=FakeNotices(),
                lines=SqlGenerationLines(self.sessions),
            )
        ).run_once()

    async def carousel(self, company: str | None) -> str:
        """A stored carousel of a company; None is a row from before profiles."""
        project_id = str(uuid4())
        async with self.sessions() as session:
            await session.execute(
                insert(CarouselProjectModel.__table__).values(
                    id=project_id,
                    title="t",
                    topic="t",
                    audience="a",
                    niche="n",
                    business_profile_key=company,
                )
            )
            await session.commit()
        return project_id

    async def automatic(self, company: str | None) -> str:
        """An automatic drive handed to the queue."""
        project_id = await self.carousel(company)
        await self.store.stage(autopilot_stage(str(uuid4()), project_id))
        await self.dispatch()
        return project_id

    async def approved(self, company: str | None) -> str:
        """A step a person approved, handed to the queue."""
        project_id = await self.carousel(company)
        await self.store.stage(
            resume_stage(
                WorkflowResumePayload(
                    project_id=project_id,
                    action="approve",
                    reviewer_id="u1",
                    project_title="Secret topic",
                ),
                1,
            )
        )
        await self.dispatch()
        return project_id

    async def served(self, project_id: str, ago: timedelta) -> None:
        """A phase of the carousel ran ``ago``."""
        async with self.sessions() as session:
            run_id = await session.scalar(
                select(GenerationRunModel.id).where(
                    GenerationRunModel.carousel_project_id == project_id
                )
            )
            session.add(
                CarouselGenerationEventModel(
                    id=uuid4(),
                    generation_run_id=run_id,
                    carousel_project_id=project_id,
                    kind="autopilot_drive",
                    event_type="phase.started",
                    phase="outline",
                    outcome="running",
                    occurred_at=datetime.now(UTC) - ago,
                    details={},
                )
            )
            await session.commit()

    async def runs(self) -> list[GenerationRun]:
        """Every active run, oldest first."""
        return await self.store.dispatched_active(_BATCH)

    async def pick(self) -> str | None:
        """The carousel of the job a worker with one slot picks next."""
        jobs = await self.queries.dequeue(
            batch_size=1,
            entrypoints={QueueEntrypoint(ENTRYPOINT): EntrypointExecutionParameter(0)},
            queue_manager_id=QueueManagerId(uuid4()),
            global_concurrency_limit=None,
            heartbeat_timeout=timedelta(seconds=300),
        )
        if not jobs:
            return None
        run = await self.store.get(UUID(jobs[0].payload.decode()))
        assert run is not None
        await self.store.mark_running(run.id)
        return run.carousel_project_id

    async def ahead(self, project_id: str) -> int | None:
        """What the carousel's page is told."""
        async with self.sessions() as session:
            return (await run_turn(session, project_id)).ahead


@pytest_asyncio.fixture(loop_scope="function")
async def queue() -> AsyncIterator[_Queue]:
    dsn = PG_URL.replace("+asyncpg", "", 1)
    schema = f"line_{uuid4().hex[:12]}"
    admin = await asyncpg.connect(dsn)
    await admin.execute(f'CREATE SCHEMA "{schema}"')
    connection = await asyncpg.connect(dsn, server_settings={"search_path": schema})
    engine = create_async_engine(
        PG_URL, connect_args={"server_settings": {"search_path": schema}}
    )
    try:
        queries = Queries(AsyncpgDriver(connection))
        await queries.install(create_schema=False)
        async with engine.begin() as sql:
            await sql.run_sync(Base.metadata.create_all)
        yield _Queue(queries, async_sessionmaker(engine, expire_on_commit=False))
    finally:
        await engine.dispose()
        await connection.close()
        await admin.execute(f'DROP SCHEMA "{schema}" CASCADE')
        await admin.close()


async def test_the_worker_takes_turns_between_companies(queue: _Queue) -> None:
    """Scenario: The worker follows the line"""
    owner = [await queue.automatic(OWNER_ROW) for _ in range(3)]
    acme = [await queue.approved(ACME) for _ in range(2)]
    await queue.served(owner[0], timedelta(minutes=1))
    await queue.dispatch()
    picked = [await queue.pick() for _ in range(5)]
    assert picked == [acme[0], owner[0], acme[1], owner[1], owner[2]]


async def test_an_idle_worker_starts_with_the_right_company(queue: _Queue) -> None:
    """Scenario: Work that arrives together is handed over in turn"""
    owner, acme = await queue.carousel(OWNER_ROW), await queue.carousel(ACME)
    for project_id in (owner, acme):
        await queue.store.stage(autopilot_stage(str(uuid4()), project_id))
    await queue.served(owner, timedelta(minutes=1))
    new = await queue.store.undispatched(_BATCH)
    assert [run.carousel_project_id for run in new] == [owner, acme]
    await queue.dispatch()
    handed = sorted(await queue.runs(), key=lambda run: run.pgq_job_id or 0)
    assert [run.carousel_project_id for run in handed] == [acme, owner]


async def test_a_row_without_a_profile_is_in_the_owners_line(queue: _Queue) -> None:
    """Scenario: One company alone keeps the arrival order"""
    order = [
        await queue.automatic(OWNER_ROW),
        await queue.automatic("pedro"),
        await queue.automatic(OWNER_ROW),
    ]
    assert [await queue.pick() for _ in order] == order


async def test_a_retry_is_not_started_before_its_time(queue: _Queue) -> None:
    """Scenario: A job waiting for a retry does not use up its company's turn"""
    retried, ready = await queue.approved(ACME), await queue.approved(ACME)
    async with queue.sessions() as session:
        run = await session.scalar(
            select(GenerationRunModel).where(
                GenerationRunModel.carousel_project_id == retried
            )
        )
    attempt = await queue.store.mark_running(run.id)
    await queue.store.mark_waiting(
        RetryCommand(
            run_id=run.id,
            attempt_id=attempt,
            next_attempt_at=datetime.now(UTC) + timedelta(minutes=10),
            error_code="waiting",
            error="",
        )
    )
    await queue.queries.driver.execute(
        "UPDATE pgqueuer SET execute_after = NOW() + INTERVAL '10 min' WHERE id = $1",
        run.pgq_job_id,
    )
    await queue.dispatch()
    assert await queue.pick() == ready
    assert await queue.pick() is None


async def test_the_page_is_told_how_many_are_ahead(queue: _Queue) -> None:
    """Scenario: The screen says how many are ahead"""
    running = await queue.automatic(OWNER_ROW)
    assert await queue.pick() == running
    waiting = [await queue.automatic(OWNER_ROW) for _ in range(3)]
    mine = await queue.approved(ACME)
    assert await queue.ahead(mine) == 1
    await queue.served(running, timedelta(0))
    second = await queue.approved(ACME)
    assert await queue.ahead(second) == 3
    assert await queue.ahead(waiting[0]) is None


async def test_the_page_gets_the_real_start_time(queue: _Queue) -> None:
    """Scenario: The clock starts with the work"""
    mine = await queue.approved(ACME)
    async with queue.sessions() as session:
        staged = await session.scalar(select(GenerationRunModel.created_at))
        waiting = await run_turn(session, mine)
        assert waiting.started_at is None
    assert await queue.pick() == mine
    async with queue.sessions() as session:
        turn = await run_turn(session, mine)
    assert turn.ahead is None
    assert turn.started_at is not None
    assert turn.started_at > staged
    assert waiting.action == turn.action == "approve"


async def test_the_shown_order_is_the_order_that_runs(queue: _Queue) -> None:
    """Scenario: The worker follows the line"""
    for company in (OWNER_ROW, OWNER_ROW, ACME, ACME):
        await queue.automatic(company)
    arrival = [run.carousel_project_id for run in await queue.runs()]
    async with queue.sessions() as session:
        snapshot = await SqlQueueControl(session).snapshot()
        rows = await session.execute(
            select(GenerationRunModel.id, GenerationRunModel.carousel_project_id)
        )
        carousels = {str(run_id): project for run_id, project in rows.all()}
    shown = [
        carousels[place.entry.id]
        for place in queue_placements(snapshot, datetime.now(UTC))
    ]
    assert shown != arrival
    assert [await queue.pick() for _ in shown] == shown


async def test_a_started_run_keeps_its_number(queue: _Queue) -> None:
    """Scenario: The worker follows the line"""
    await queue.approved(ACME)
    async with queue.sessions() as session:
        run_id = await session.scalar(select(GenerationRunModel.id))
        await session.execute(update(GenerationRunModel).values(status="running"))
        await session.commit()
    await SqlGenerationLines(queue.sessions).save({run_id: 99})
    run = await queue.store.get(run_id)
    assert run is not None
    assert run.payload["line"] != 99
