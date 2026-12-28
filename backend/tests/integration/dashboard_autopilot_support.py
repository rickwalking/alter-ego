"""A real workflow graph and generation worker around the dashboard autopilot.

Only the writing of each step is a stand-in; the graph, the approvals, the queue rows
and the job handler are the real ones. On Postgres every test has its own schema.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import FastAPI
from langgraph.checkpoint.memory import MemorySaver
from PIL import Image
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

import rag_backend.infrastructure.database.config as db_config
from rag_backend.application.services.carousel import (
    editorial_finalize,
)
from rag_backend.application.services.carousel import (
    editorial_workflow_resume_runner as resume_runner,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
)
from rag_backend.domain.models import CarouselProject, CarouselSlide, CarouselStatus
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import Base, get_session_maker
from rag_backend.infrastructure.database.models import (
    CarouselProjectModel,
    UserModel,
)
from rag_backend.modules.autopilot.webhook_constants import APP_STATE_ENGINE
from rag_backend.modules.business_profile import (
    DEFAULT_BUSINESS_PROFILE_KEY as PERSONAL,
)
from rag_backend.modules.business_profile import (
    company_chosen,
    stamp_chosen_profile,
)
from rag_backend.modules.dashboard_autopilot import (
    DashboardAutopilotConfig,
    dashboard_autopilot_pass,
)
from rag_backend.modules.dashboard_autopilot.bootstrap import autopilot_control
from rag_backend.modules.dashboard_autopilot.domain.models import AutopilotView, Turn
from rag_backend.modules.editorial.public import CarouselAutomationAcl
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.integration.generation_queue_support import run_queued_generation
from tests.integration.pg_schema_support import isolated_schema
from tests.integration.queue_flow_db_support import on_postgres

ME = "autopilot-user"
_WRITTEN = {PHASE_OUTLINE: "outline", PHASE_CONTENT: "persona_scores"}
"""Where the text of a step is kept: like the real writer, it writes it once."""
_FINDING = {"title": "Finding", "content": "What the source says."}


@dataclass
class StandInWriter:
    """Writes the least that passes the checks of each step."""

    slides: int = 0
    pictures: list[str] = field(default_factory=list)
    score: float = 90.0
    wrote: list[str] = field(default_factory=list)
    fails_at: str = ""
    texts: object = None

    async def write(self, state: CarouselWorkflowState) -> dict[str, object]:
        """The artifacts of the step that starts."""
        phase = str(state.get("current_phase", ""))
        if state.get(_WRITTEN.get(phase, "")):
            return {}
        self.wrote.append(phase)
        if phase == self.fails_at:
            raise RuntimeError(phase)
        if phase == PHASE_OUTLINE:
            return {"outline": [{"title": f"Slide {n}"} for n in range(self.slides)]}
        if phase == PHASE_CONTENT:
            return {
                **({"localized_slides": self.texts} if self.texts else {}),
                "persona_scores": {"slide_1": {"overall": self.score}},
                "presentation_validation": {"blocking": False, "violations": []},
            }
        if phase == PHASE_IMAGES:
            return {"image_assets": list(self.pictures)}
        return {}


@dataclass
class AutopilotWorld:
    """The database, the engine and the writer of one test."""

    engine: AsyncEngine
    service: EditorialWorkflowService
    writer: StandInWriter
    checkpoints: MemorySaver

    async def carousel(self, company: str | None, phase: str = PHASE_RESEARCH) -> str:
        """A carousel of ``company`` that waits after its research."""
        project = CarouselProject(
            topic="Topic",
            audience="People",
            niche="Niche",
            content_mode="educational" if company else "news_analysis",
        )
        with company_chosen(company or PERSONAL):
            stamp_chosen_profile(project)
        async with get_session_maker()() as session:
            made = await PostgresCarouselRepository(session).create_project(project)
            project_id = str(made.id)
            self.writer.slides = await CarouselAutomationAcl(session).slide_total(
                project_id
            )
            await session.commit()
        await self.change(project_id, owner_id=ME, is_public=False)
        await self.service._orchestrator.start(
            project_id,
            {"topic": "Topic"},
            research_findings=[dict(_FINDING) for _source in range(5)],
        )
        await self.change(
            project_id, current_phase=phase, phase_status="awaiting_human"
        )
        return project_id

    async def illustrate(self, project_id: str, picture: Path) -> None:
        """Give the carousel one slide with a picture, made at the pictures step."""
        async with get_session_maker()() as session:
            await PostgresCarouselRepository(session).create_slide(
                CarouselSlide(
                    project_id=UUID(project_id),
                    slide_number=2,
                    slide_type="content",
                    heading="Heading",
                    body="Body.",
                    image_prompt="A quiet harbor",
                )
            )
            await session.commit()
        Image.new("RGB", (64, 64)).save(picture, "JPEG")
        self.writer.pictures = [str(picture)]

    async def change(self, project_id: str, **values: object) -> None:
        """Set columns of the carousel."""
        async with get_session_maker()() as session:
            await session.execute(
                update(CarouselProjectModel)
                .where(CarouselProjectModel.id == project_id)
                .values(**values)
            )
            await session.commit()

    async def turn(self, project_id: str, is_on: bool = True, user: str = ME) -> None:
        """Someone turns the switch."""
        async with get_session_maker()() as session:
            await autopilot_control(session).turn(project_id, Turn(is_on, user))
            await session.commit()

    async def look(self) -> int:
        """One look of the generation worker; how many steps it approved."""
        return await dashboard_autopilot_pass(
            DashboardAutopilotConfig(
                sessions=get_session_maker(),
                engine_factory=lambda: self.service,
                stale_after_seconds=180,
            )
        )

    async def work(self) -> int:
        """Run what is queued, the way the generation worker does."""
        app = FastAPI()
        setattr(app.state, APP_STATE_ENGINE, lambda: self.service)
        app.state.carousel_checkpointer = self.checkpoints
        return await run_queued_generation(app)

    async def view(self, project_id: str) -> AutopilotView:
        """What the switch shows."""
        async with get_session_maker()() as session:
            shown = await autopilot_control(session).view(project_id)
        assert shown is not None
        return shown

    async def row(self, project_id: str) -> CarouselProjectModel:
        """The carousel as stored."""
        async with get_session_maker()() as session:
            found = await session.get(CarouselProjectModel, project_id)
        assert found is not None
        return found

    async def queued(self) -> list[GenerationRunModel]:
        """Every step that was ever queued, oldest first."""
        async with get_session_maker()() as session:
            rows = select(GenerationRunModel).order_by(GenerationRunModel.created_at)
            return list(await session.scalars(rows))


@asynccontextmanager
async def _database(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    if on_postgres():
        async with isolated_schema(tuple(Base.metadata.tables)) as engine:
            yield engine
        return
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'autopilot.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@asynccontextmanager
async def autopilot_world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AutopilotWorld]:
    """A database with one user, the real graph and a stand-in writer."""
    writer = StandInWriter()

    async def _write(
        _runner: PhaseArtifactRunner, state: CarouselWorkflowState
    ) -> dict[str, object]:
        return await writer.write(state)

    async def _no_beat(_project_id: str, _epoch: int) -> bool:
        return True

    async def _no_files(
        db: AsyncSession, project_id: str
    ) -> editorial_finalize.CarouselFinalizeResult:
        writer.wrote.append("files")
        await db.execute(
            update(CarouselProjectModel)
            .where(CarouselProjectModel.id == project_id)
            .values(status=CarouselStatus.COMPLETED.value)
        )
        await db.commit()
        return editorial_finalize.CarouselFinalizeResult(completed=True, errors=())

    monkeypatch.setattr(PhaseArtifactRunner, "ensure_for_phase", _write)
    monkeypatch.setattr(
        editorial_finalize, "finalize_carousel_after_images_approval", _no_files
    )
    if not on_postgres():
        monkeypatch.setattr(resume_runner, "write_run_heartbeat_once", _no_beat)
    async with _database(tmp_path) as engine:
        previous = db_config.c_engine
        db_config.c_engine = engine
        try:
            async with get_session_maker()() as session:
                session.add(
                    UserModel(
                        id=ME,
                        email="me@example.com",
                        full_name="Me",
                        hashed_password="hash",
                        role="editor",
                    )
                )
                await session.commit()
            checkpoints = MemorySaver()
            service = EditorialWorkflowService(
                EditorialWorkflowConfig(llm=None, checkpointer=checkpoints)
            )
            yield AutopilotWorld(engine, service, writer, checkpoints)
        finally:
            db_config.c_engine = previous


__all__ = ["ME", "AutopilotWorld", "StandInWriter", "autopilot_world"]
