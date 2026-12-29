"""Shared helpers for carousel consolidation integration tests."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import jwt
from httpx import AsyncClient

from rag_backend.domain.constants import JWT_ALGORITHM, JWT_TYPE_AUTH
from rag_backend.domain.constants.blog_post import BlogPostOrigin, BlogPostStatus
from rag_backend.domain.models import (
    CarouselProject,
    CarouselStatus,
    CarouselTheme,
    User,
    UserRole,
)
from tests.integration.generation_queue_support import run_queued_generation

TEST_SECRET = "test-secret-for-carousel-consolidation-tests!!"
OUTPUT_ROOT = TemporaryDirectory(prefix="test-carousel-output-")
"""Holds every carousel folder of this run; removed when the run ends."""


def parse_sse_events(text: str) -> list[dict[str, object]]:
    """Parse raw SSE response text into event dicts."""
    events: list[dict[str, object]] = []
    buffer = ""
    for line in text.split("\n"):
        if line.startswith("data: "):
            buffer = line[6:]
            continue
        if line == "" and buffer:
            try:
                parsed = json.loads(buffer)
            except json.JSONDecodeError:
                buffer = ""
                continue
            if isinstance(parsed, dict):
                events.append(parsed)
            buffer = ""
    if buffer:
        try:
            parsed = json.loads(buffer)
        except json.JSONDecodeError:
            return events
        if isinstance(parsed, dict):
            events.append(parsed)
    return events


async def _empty_sse_listen(
    project_id: str,
    keepalive_seconds: float = 30,
) -> AsyncIterator[dict[str, object]]:
    """Terminate SSE immediately after the initial snapshot (test helper)."""
    del project_id, keepalive_seconds
    if False:
        yield {}


async def get_workflow_stream_status(
    client: AsyncClient,
    project_id: str,
    headers: dict[str, str],
) -> int:
    """Return HTTP status for the workflow SSE route without blocking on the body."""
    response = await client.get(
        f"/api/carousels/{project_id}/workflow/stream",
        headers=headers,
    )
    return response.status_code


async def fetch_workflow_stream_snapshot(
    client: AsyncClient,
    project_id: str,
    headers: dict[str, str],
) -> tuple[int, list[dict[str, object]]]:
    """Fetch the initial SSE snapshot via a finite response body.

    httpx ASGITransport deadlocks on long-lived ``client.stream`` reads, so tests
    patch ``WorkflowSseHub.listen`` to exit after the connect snapshot.
    """
    with patch(
        "rag_backend.application.services.carousel.workflow_sse_hub.WorkflowSseHub.listen",
        _empty_sse_listen,
    ):
        response = await client.get(
            f"/api/carousels/{project_id}/workflow/stream",
            headers=headers,
        )
    if response.status_code != 200:
        return response.status_code, []
    return response.status_code, parse_sse_events(response.text)


async def collect_hub_events_during(
    project_id: str,
    action: Callable[[], Awaitable[None]],
    *,
    expected_count: int = 1,
    timeout: float = 5.0,
) -> list[dict[str, object]]:
    """Collect workflow SSE hub events emitted while ``action`` runs."""
    from rag_backend.application.services.carousel.editorial_workflow_support import (
        SSE_EVENT_KEEPALIVE,
    )
    from rag_backend.application.services.carousel.workflow_sse_hub import (
        SSE_EVENT_KEY,
        get_workflow_sse_hub,
    )

    hub = get_workflow_sse_hub()
    received: list[dict[str, object]] = []

    async def listen() -> None:
        async for event in hub.listen(project_id, keepalive_seconds=0.05):
            if event.get(SSE_EVENT_KEY) == SSE_EVENT_KEEPALIVE:
                continue
            received.append(event)
            if len(received) >= expected_count:
                break

    listener = asyncio.create_task(listen())
    await asyncio.sleep(0)
    await asyncio.wait_for(asyncio.gather(action(), listener), timeout=timeout)
    return received


async def create_user(email: str, role: UserRole) -> User:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.user_repository import (
        PostgresUserRepository,
    )

    session_maker = get_session_maker()
    async with session_maker() as session:
        repo = PostgresUserRepository(session)
        user = User(
            email=email,
            full_name=email.split("@")[0].title(),
            role=role,
            hashed_password="not-used",
        )
        created = await repo.create(user)
        await session.commit()
        return created


def auth_header(user: User) -> dict[str, str]:
    token = jwt.encode(
        {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
            "type": JWT_TYPE_AUTH,
            "exp": datetime.now(UTC) + timedelta(hours=1),
            "iat": datetime.now(UTC),
        },
        TEST_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return {"Authorization": f"Bearer {token}"}


def new_output_dir() -> str:
    """A folder for one carousel only.

    Test files run beside each other in several processes, so two carousels on one
    folder would check files that the other is still writing.
    """
    return str(Path(OUTPUT_ROOT.name) / uuid4().hex)


async def create_carousel(
    owner: User,
    *,
    is_public: bool = False,
    blog_markdown: str | None = "# Draft\n\nBody",
) -> str:
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )
    from rag_backend.infrastructure.database.config import get_session_maker

    session_maker = get_session_maker()
    async with session_maker() as session:
        repo = PostgresCarouselRepository(session)
        project = CarouselProject(
            topic="Consolidation Test",
            audience="Devs",
            niche="AI",
            theme=CarouselTheme.AI_COMPETITION,
            owner_id=str(owner.id),
            is_public=is_public,
            blog_markdown=blog_markdown,
            output_dir=new_output_dir(),
        )
        created = await repo.create_project(project)
        await session.commit()
        return str(created.id)


async def seed_carousel_blog_row(
    project_id: str,
    *,
    status: BlogPostStatus = BlogPostStatus.PUBLISHED,
    markdown: str = "# Public\n\nVisible",
) -> str:
    """Insert the canonical ``origin='carousel'`` blog row for a project.

    A carousel save no longer creates/auto-publishes a blog row, and
    the legacy carousel-blog read is public for anonymous callers only when this
    row is ``published``. Tests that exercise the public read seed the row
    explicitly instead of relying on the removed auto-create.
    """
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models import BlogPostModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        row = BlogPostModel.from_entity({
            "id": str(uuid4()),
            "project_id": project_id,
            "origin": BlogPostOrigin.CAROUSEL.value,
            "title": "Public",
            "slug": f"carousel-{project_id}",
            "status": status.value,
            "content": {"markdown": markdown, "translations": {"pt": markdown}},
        })
        session.add(row)
        await session.commit()
        return str(row.id)


async def create_minimal_carousel_artifacts(
    project_id: str,
    output_dir: str | None = None,
    slide_count: int = 7,
) -> str:
    """Create minimal on-disk artifacts and DB slides for artifact health checks.

    The files go to the carousel's own folder unless another one is named.
    """
    from uuid import UUID

    from rag_backend.domain.models import CarouselSlide
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )
    from rag_backend.infrastructure.database.config import get_session_maker

    session_maker = get_session_maker()
    if output_dir is None:
        async with session_maker() as session:
            project = await PostgresCarouselRepository(session).get_project_by_id(
                UUID(project_id)
            )
        assert project is not None
        assert project.output_dir is not None
        output_dir = project.output_dir
    out_path = Path(output_dir)
    for lang in ("pt", "en"):
        lang_dir = out_path / lang
        lang_dir.mkdir(parents=True, exist_ok=True)
        hd_dir = lang_dir / "hd"
        hd_dir.mkdir(parents=True, exist_ok=True)
    images_dir = out_path / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    import io

    from PIL import Image

    def _make_jpeg(width: int, height: int) -> bytes:
        img = Image.new("RGB", (width, height), color="red")
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        return buf.getvalue()

    standard_bytes = _make_jpeg(1080, 1350)
    hd_bytes = _make_jpeg(2160, 2700)

    for i in range(1, slide_count + 1):
        for lang in ("pt", "en"):
            (out_path / lang / f"slide_{i}.jpg").write_bytes(standard_bytes)
            (out_path / lang / "hd" / f"slide_{i}.jpg").write_bytes(hd_bytes)
        (images_dir / f"slide_{i}.jpg").write_bytes(standard_bytes)

    from pypdf import PdfWriter

    for lang in ("pt", "en"):
        pdf_path = out_path / lang / "carousel.pdf"
        writer = PdfWriter()
        for _ in range(slide_count):
            writer.add_blank_page(612, 792)
        writer.write(str(pdf_path))

    async with session_maker() as session:
        repo = PostgresCarouselRepository(session)
        for i in range(1, slide_count + 1):
            slide = CarouselSlide(
                project_id=UUID(project_id),
                slide_number=i,
                slide_type="content",
                heading=f"Slide {i}",
                body=f"Body {i}",
                image_prompt=f"Prompt {i}",
            )
            await repo.create_slide(slide)
        await session.commit()
    return output_dir


async def set_carousel_status(project_id: str, status: CarouselStatus) -> None:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        if model is not None:
            model.status = status.value
            await session.commit()


async def set_workflow_status(project_id: str, workflow_status: str) -> None:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        if model is not None:
            model.workflow_status = workflow_status
            await session.commit()


async def seed_workflow_assigned_reviewer(
    client: AsyncClient,
    project_id: str,
    reviewer_id: str,
) -> None:
    from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
    from rag_backend.application.services.carousel.workflow_state import (
        get_initial_carousel_state,
    )
    from rag_backend.domain.constants.carousel_workflow import (
        PHASE_RESEARCH,
        PHASE_STATUS_AWAITING_HUMAN,
    )

    checkpointer = client.app.state.carousel_checkpointer  # type: ignore[attr-defined]
    engine = CarouselWorkflowEngine(checkpointer=checkpointer)
    brief = {"topic": "Test", "audience": "Devs", "brief": "Brief", "sources": []}
    initial = get_initial_carousel_state(project_id, brief)
    await engine.start(
        project_id,
        brief,
        research_findings=list(initial.get("research_findings") or []),
    )
    await engine.update_state(
        project_id,
        {
            "assigned_reviewer_id": reviewer_id,
            "current_phase": PHASE_RESEARCH,
            "phase_status": PHASE_STATUS_AWAITING_HUMAN,
        },
    )
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        if model is not None:
            model.assigned_reviewer_id = reviewer_id
            await session.commit()


async def seed_workflow_phase(
    client: AsyncClient,
    project_id: str,
    *,
    phase: str,
    phase_status: str,
    extra_state: dict[str, object] | None = None,
) -> None:
    from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
    from rag_backend.application.services.carousel.workflow_state import (
        get_initial_carousel_state,
    )

    checkpointer = client.app.state.carousel_checkpointer  # type: ignore[attr-defined]
    engine = CarouselWorkflowEngine(checkpointer=checkpointer)
    brief = {"topic": "Test", "audience": "Devs", "brief": "Brief", "sources": []}
    initial = get_initial_carousel_state(project_id, brief)
    await engine.start(
        project_id,
        brief,
        research_findings=list(initial.get("research_findings") or []),
    )
    state_update: dict[str, object] = {
        "current_phase": phase,
        "phase_status": phase_status,
    }
    if extra_state:
        state_update.update(extra_state)
    await engine.update_state(project_id, state_update)

    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        if model is not None:
            model.current_phase = phase
            model.phase_status = phase_status
            await session.commit()


async def get_lock_version(project_id: str) -> int:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        return int(model.lock_version or 1)


async def set_project_phase_progress(
    project_id: str,
    phase_progress: dict[str, object],
) -> None:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    session_maker = get_session_maker()
    async with session_maker() as session:
        model = await session.get(CarouselProjectModel, project_id)
        if model is not None:
            model.phase_progress = phase_progress
            await session.commit()


async def drain_background_tasks(client: AsyncClient) -> None:
    """Run the queued workflow resumes the way the generation worker does."""
    await run_queued_generation(client.app)


async def wait_for_workflow_state(
    client: AsyncClient,
    project_id: str,
    headers: dict[str, str],
    *,
    phase: str | None = None,
    phase_status: str | None = None,
    timeout: float = 10.0,
) -> dict[str, object]:
    """Poll workflow state until expected phase fields are present."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        response = await client.get(
            f"/api/carousels/{project_id}/workflow/state",
            headers=headers,
        )
        if response.status_code == 200:
            payload = response.json()
            if phase is not None and payload.get("current_phase") != phase:
                await asyncio.sleep(0.05)
                continue
            if phase_status is not None and payload.get("phase_status") != phase_status:
                await asyncio.sleep(0.05)
                continue
            return payload
        await asyncio.sleep(0.05)
    raise AssertionError("Timed out waiting for workflow state")
