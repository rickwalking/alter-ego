"""Two jobs at once through the real worker loop, on Postgres.

Feature: backend/tests/features/two_carousels_at_once_ae0701.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID, uuid4

import asyncpg
import pytest
import pytest_asyncio
from pgqueuer import PgQueuer
from pgqueuer.adapters.drivers.asyncpg import AsyncpgDriver
from pgqueuer.adapters.persistence.queries import Queries
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from rag_backend.infrastructure.database.config import Base
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.generation_queue.application.dispatcher import (
    Dispatcher,
    DispatcherDependencies,
)
from rag_backend.modules.generation_queue.application.job_handler import (
    Verdict,
    VerdictKind,
)
from rag_backend.modules.generation_queue.application.seats import Seats
from rag_backend.modules.generation_queue.constants import ENTRYPOINT
from rag_backend.modules.generation_queue.domain.models import (
    WorkflowResumePayload,
    autopilot_stage,
    resume_stage,
)
from rag_backend.modules.generation_queue.infrastructure.lines import (
    SqlGenerationLines,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from rag_backend.modules.generation_queue.infrastructure.pgq_gateway import (
    PgQueuerJobQueue,
)
from rag_backend.modules.generation_queue.infrastructure.repository import (
    SqlGenerationRunStore,
)
from rag_backend.worker.drain import DrainFiles, DrainSwitch, JobGate
from rag_backend.worker.main import job_entrypoint
from tests.integration.pg_schema_support import PG_URL, requires_postgres
from tests.unit.modules.generation_queue.queue_fakes import (
    FakeActiveAutopilot,
    FakeNotices,
)

pytestmark = [pytest.mark.integration, requires_postgres]

ACME = "acme"
OWNER = None
_SOON = 20.0


@dataclass
class _Handler:
    """Holds every job until the test lets it end."""

    sessions: async_sessionmaker[AsyncSession]
    started: list[str] = field(default_factory=list)
    ends: dict[str, asyncio.Event] = field(default_factory=dict)

    async def handle(self, run_id: UUID) -> Verdict:
        async with self.sessions() as session:
            project = await session.scalar(
                select(GenerationRunModel.carousel_project_id).where(
                    GenerationRunModel.id == run_id
                )
            )
        assert project is not None
        self.ends[project] = asyncio.Event()
        self.started.append(project)
        await self.ends[project].wait()
        return Verdict(VerdictKind.DONE)

    async def until_started(self, *projects: str) -> None:
        async with asyncio.timeout(_SOON):
            while not set(projects) <= set(self.started):
                await asyncio.sleep(0.05)


@dataclass
class _Worker:
    """One worker process over a real queue."""

    pgq: PgQueuer
    sessions: async_sessionmaker[AsyncSession]
    handler: _Handler

    async def carousel(self, company: str | None) -> str:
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
        project_id = await self.carousel(company)
        store = SqlGenerationRunStore(self.sessions)
        await store.stage(autopilot_stage(str(uuid4()), project_id))
        return project_id

    async def approved(self, company: str | None) -> str:
        project_id = await self.carousel(company)
        command = WorkflowResumePayload(
            project_id=project_id,
            action="approve",
            reviewer_id="u1",
            project_title="t",
        )
        await SqlGenerationRunStore(self.sessions).stage(resume_stage(command, 1))
        return project_id

    async def start(self, places: int, tmp_path: Path) -> asyncio.Task[None]:
        queue = PgQueuerJobQueue(Queries(self.pgq.connection))
        lines = SqlGenerationLines(self.sessions)
        await Dispatcher(
            DispatcherDependencies(
                store=SqlGenerationRunStore(self.sessions),
                queue=queue,
                autopilot=FakeActiveAutopilot(),
                notices=FakeNotices(),
                lines=lines,
            )
        ).run_once()
        files = DrainFiles(drain=tmp_path / "drain", busy=tmp_path / "busy")
        self.pgq.entrypoint(ENTRYPOINT, concurrency_limit=places, on_failure="hold")(
            job_entrypoint(
                self.handler, JobGate(DrainSwitch(files)), Seats(places, lines, queue)
            )
        )
        return asyncio.create_task(self.pgq.run(batch_size=places))

    async def stop(self, task: asyncio.Task[None]) -> None:
        self.pgq.shutdown.set()
        for end in self.handler.ends.values():
            end.set()
        await asyncio.wait_for(task, timeout=_SOON)

    async def runs(self) -> dict[str, tuple[str, int]]:
        async with self.sessions() as session:
            rows = await session.execute(
                text(
                    "SELECT carousel_project_id, status, attempts FROM generation_runs"
                )
            )
            return {row[0]: (row[1], row[2]) for row in rows.all()}


@pytest_asyncio.fixture(loop_scope="function")
async def worker() -> AsyncIterator[_Worker]:
    dsn = PG_URL.replace("+asyncpg", "", 1)
    schema = f"seats_{uuid4().hex[:12]}"
    admin = await asyncpg.connect(dsn)
    await admin.execute(f'CREATE SCHEMA "{schema}"')
    connection = await asyncpg.connect(dsn, server_settings={"search_path": schema})
    engine = create_async_engine(
        PG_URL, connect_args={"server_settings": {"search_path": schema}}
    )
    try:
        pgq = PgQueuer(AsyncpgDriver(connection))
        await Queries(pgq.connection).install(create_schema=False)
        async with engine.begin() as sql:
            await sql.run_sync(Base.metadata.create_all)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        yield _Worker(pgq, sessions, _Handler(sessions))
    finally:
        await engine.dispose()
        await connection.close()
        await admin.execute(f'DROP SCHEMA "{schema}" CASCADE')
        await admin.close()


async def test_a_company_runs_beside_the_owners_automatic_work(
    worker: _Worker, tmp_path: Path
) -> None:
    """Scenario: Two companies run at the same time"""
    first, second = [await worker.automatic(OWNER) for _ in range(2)]
    acme = await worker.approved(ACME)
    task = await worker.start(2, tmp_path)
    await worker.handler.until_started(first, acme)
    await asyncio.sleep(1)
    assert second not in worker.handler.started
    assert (await worker.runs())[second] == ("queued", 0)
    # Scenario: A job that was put back runs as soon as a place is free
    worker.handler.ends[first].set()
    await worker.handler.until_started(second)
    assert not worker.handler.ends[acme].is_set()
    await worker.stop(task)


async def test_one_company_never_takes_both_places(
    worker: _Worker, tmp_path: Path
) -> None:
    """Scenario: One company never takes both places"""
    first, second = [await worker.approved(ACME) for _ in range(2)]
    task = await worker.start(2, tmp_path)
    await worker.handler.until_started(first)
    await asyncio.sleep(1)
    assert worker.handler.started == [first]
    worker.handler.ends[first].set()
    await worker.handler.until_started(second)
    await worker.stop(task)


async def test_one_place_runs_one_job(worker: _Worker, tmp_path: Path) -> None:
    """Scenario: One place works as before"""
    first = await worker.approved(ACME)
    owner = await worker.automatic(OWNER)
    task = await worker.start(1, tmp_path)
    await worker.handler.until_started(first)
    await asyncio.sleep(1)
    assert worker.handler.started == [first]
    worker.handler.ends[first].set()
    await worker.handler.until_started(owner)
    await worker.stop(task)
