"""Schedule an Instagram publish from the publish page, through the HTTP routes.

Gherkin: tests/features/site_publish_schedule.feature

Real: the app, the routes, the site schedule service and store, the carousel publish
source, the due sweep on its SQLite session. Fake: Graph (the manual publisher).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_STATUS_AWAITING_HUMAN,
)
from rag_backend.domain.models import UserRole
from rag_backend.domain.protocols import PublishResult
from rag_backend.infrastructure.container import Container
from rag_backend.infrastructure.database.models.event_outbox import EventOutboxModel
from rag_backend.modules.autopilot.bootstrap_schedule import (
    site_scheduled_publish_sweep,
)
from rag_backend.modules.autopilot.constants import (
    EVENT_TYPE_STATE_CHANGED,
    PAYLOAD_DETAIL,
    PAYLOAD_REASON,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TopicCandidate,
)
from rag_backend.modules.autopilot.domain.publish import (
    ManualPublishCommand,
    ManualPublishOutcome,
)
from rag_backend.modules.autopilot.domain.schedule import when_label
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.autopilot.infrastructure.site_schedule_store import (
    SqlSiteScheduleStore,
)
from rag_backend.modules.autopilot.webhook_constants import APP_STATE_ENGINE
from tests.integration.test_publish_api import (
    SAVED_CAPTION,
    _auth_headers,
    _create_user,
    _seed_completed_project,
    _test_settings,
)

__all__ = ["_test_settings"]

_BASE_URL = "https://public.test"


@dataclass
class _Api:
    client: AsyncClient
    container: Container


@pytest_asyncio.fixture
async def api(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[_Api]:
    """The app on an in-memory SQLite database, with an editorial engine wired."""
    from sqlalchemy.ext.asyncio import create_async_engine

    import rag_backend.infrastructure.database.config as db_config
    from rag_backend.api.app import create_app
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.infrastructure.container import get_container
    from rag_backend.infrastructure.database.config import Base, close_db

    monkeypatch.setenv("CAROUSEL_PUBLIC_BASE_URL", _BASE_URL)
    get_settings.cache_clear()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    db_config.c_engine = engine
    editor = await _create_user("editor@example.com", UserRole.EDITOR)
    app = create_app()
    setattr(app.state, APP_STATE_ENGINE, AsyncMock())
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers=_auth_headers(editor),
    ) as client:
        yield _Api(client=client, container=get_container())
    db_config.c_engine = None
    await close_db()
    await engine.dispose()


def _session() -> AsyncSession:
    import rag_backend.infrastructure.database.config as db_config

    assert db_config.c_engine is not None
    return async_sessionmaker(db_config.c_engine, expire_on_commit=False)()


def _iso(at: datetime) -> str:
    return at.isoformat()


def _tomorrow() -> datetime:
    return (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0)


@dataclass
class _Graph:
    commands: list[ManualPublishCommand] = field(default_factory=list)

    async def publish(self, command: ManualPublishCommand) -> ManualPublishOutcome:
        self.commands.append(command)
        return ManualPublishOutcome(
            status="published", ig_post_id="IG_scheduled", error_message=None
        )


async def _schedule(api: _Api, project_id: str, at: datetime):
    return await api.client.put(
        f"/api/carousels/{project_id}/publish/instagram/schedule",
        json={"scheduled_at": _iso(at)},
    )


async def _stored(project_id: str) -> datetime | None:
    async with _session() as session:
        return await SqlSiteScheduleStore(session).get(project_id)


async def _make_due(project_id: str) -> None:
    from rag_backend.modules.autopilot.domain.site_schedule_ports import (
        SiteScheduleEntry,
    )

    past = datetime.now(UTC) - timedelta(minutes=1)
    async with _session() as session:
        await SqlSiteScheduleStore(session).put(
            SiteScheduleEntry(project_id=project_id, scheduled_at=past)
        )
        await session.commit()


async def _tick(graph: _Graph) -> int:
    async with _session() as session:
        return await site_scheduled_publish_sweep(session, graph, _BASE_URL).tick()


@pytest.mark.integration
class TestScheduleRoutes:
    # Scenario: Schedule an approved carousel for a recommended slot
    @pytest.mark.asyncio
    async def test_schedule_shows_on_the_status_and_publishes_when_due(
        self, api: _Api
    ) -> None:
        project_id = await _seed_completed_project(api.client)
        at = _tomorrow()

        resp = await _schedule(api, project_id, at)

        assert resp.status_code == 200
        assert datetime.fromisoformat(resp.json()["scheduled_at"]) == at
        status = await api.client.get(
            f"/api/carousels/{project_id}/publish/instagram/status"
        )
        assert datetime.fromisoformat(status.json()["scheduled_at"]) == at
        graph = _Graph()
        assert await _tick(graph) == 0
        await _make_due(project_id)
        assert await _tick(graph) == 1
        assert [c.caption for c in graph.commands] == [SAVED_CAPTION]
        assert graph.commands[0].image_urls[0].startswith(_BASE_URL)
        assert await _stored(project_id) is None

    # Scenario: A schedule fires once
    @pytest.mark.asyncio
    async def test_due_schedule_fires_once(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        await _make_due(project_id)
        graph = _Graph()
        assert await _tick(graph) == 1
        assert await _tick(graph) == 0
        assert len(graph.commands) == 1

    # Scenario: Refuse a time in the past
    @pytest.mark.asyncio
    async def test_past_time_is_refused(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        resp = await _schedule(api, project_id, datetime.now(UTC) - timedelta(hours=1))
        assert resp.status_code == 422
        assert resp.json()["detail"] == "schedule_time_past"
        assert await _stored(project_id) is None

    # Scenario: Refuse a time more than 30 days ahead
    @pytest.mark.asyncio
    async def test_too_far_is_refused(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        resp = await _schedule(api, project_id, datetime.now(UTC) + timedelta(days=31))
        assert resp.status_code == 422
        assert resp.json()["detail"] == "schedule_time_too_far"

    # Scenario: Refuse a time without a UTC offset
    @pytest.mark.asyncio
    async def test_a_time_without_offset_is_rejected(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        resp = await api.client.put(
            f"/api/carousels/{project_id}/publish/instagram/schedule",
            json={"scheduled_at": "2030-01-01T18:00:00"},
        )
        assert resp.status_code == 422
        assert await _stored(project_id) is None

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    async def test_before_final_review_is_refused(self, api: _Api) -> None:
        from rag_backend.infrastructure.database.models.carousel import (
            CarouselProjectModel,
        )

        project_id = await _seed_completed_project(api.client)
        async with _session() as session:
            model = await session.get(CarouselProjectModel, project_id)
            assert model is not None
            model.workflow_status = "draft"
            model.current_phase = PHASE_CONTENT
            model.phase_status = PHASE_STATUS_AWAITING_HUMAN
            await session.commit()
        resp = await _schedule(api, project_id, _tomorrow())
        assert resp.status_code == 403

    # Scenario: Cancel a schedule
    @pytest.mark.asyncio
    async def test_cancel_then_cancel_again(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        await _schedule(api, project_id, _tomorrow())
        path = f"/api/carousels/{project_id}/publish/instagram/schedule"

        assert (await api.client.delete(path)).status_code == 204
        assert await _stored(project_id) is None
        again = await api.client.delete(path)
        assert again.status_code == 409
        assert again.json()["detail"] == "not_scheduled"

    # Scenario: Publish now while scheduled
    @pytest.mark.asyncio
    async def test_publish_now_clears_the_schedule(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        await _schedule(api, project_id, _tomorrow())
        fake = AsyncMock()
        fake.publish_instagram = AsyncMock(
            return_value=PublishResult(status="published", post_id="IG_now")
        )
        api.container.instagram_publisher.override(fake)

        resp = await api.client.post(
            f"/api/carousels/{project_id}/publish/instagram", json={}
        )
        api.container.instagram_publisher.reset_override()

        assert resp.status_code == 200
        assert await _stored(project_id) is None

    # Scenario: The publish page offers recommended days and times
    @pytest.mark.asyncio
    async def test_slots(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        resp = await api.client.get(
            f"/api/carousels/{project_id}/publish/instagram/slots"
        )
        assert resp.status_code == 200
        days = resp.json()["days"]
        assert len(days) == 7
        assert all(day["times"] for day in days[1:])
        assert {"at", "time", "reason"} <= set(days[1]["times"][0])

    # Scenario: Cancel when nothing is scheduled
    @pytest.mark.asyncio
    async def test_unknown_carousel_is_404(self, api: _Api) -> None:
        resp = await api.client.delete(
            "/api/carousels/00000000-0000-0000-0000-000000000000"
            "/publish/instagram/schedule"
        )
        assert resp.status_code == 404


async def _awaiting_run(project_id: str) -> UUID:
    """An autopilot run waiting for the owner on the seeded (approved) carousel."""
    async with _session() as session:
        repo = SqlAlchemyAutopilotRepository(session)
        topic = TopicCandidate(
            candidate_id=uuid4(),
            title="Agents that ship",
            angle="a",
            why_viral="w",
            audience="builders",
            niche="ai",
            brief="b",
            sources=(),
            score=80,
            signal_hash=uuid4().hex,
            status="queued",
        )
        await repo.add_topic(topic)
        run = AutopilotRun(
            run_id=uuid4(),
            topic_candidate_id=topic.candidate_id,
            carousel_project_id=project_id,
            state=AutopilotRunState.AWAITING_OWNER,
            state_reason=None,
            publish_attempts=0,
            telegram_message_ids=(),
            ig_container_id=None,
            ig_post_id=None,
            ig_permalink=None,
        )
        await repo.add(run)
        await session.commit()
        return run.run_id


async def _run_state(run_id: UUID) -> tuple[str, datetime | None]:
    async with _session() as session:
        run = await SqlAlchemyAutopilotRepository(session).get(run_id)
        assert run is not None
        return run.state.value, run.scheduled_at


async def _state_events(run_id: UUID) -> list[dict[str, object]]:
    async with _session() as session:
        rows = await session.scalars(
            select(EventOutboxModel.payload)
            .where(
                EventOutboxModel.aggregate_id == str(run_id),
                EventOutboxModel.event_type == EVENT_TYPE_STATE_CHANGED,
            )
            .order_by(EventOutboxModel.created_at)
        )
        return [dict(row) for row in rows.all()]


@pytest.mark.integration
class TestScheduleThroughTheRun:
    # Scenario: Schedule a carousel that has an autopilot run
    @pytest.mark.asyncio
    async def test_site_schedule_moves_the_run_and_tells_telegram(
        self, api: _Api
    ) -> None:
        project_id = await _seed_completed_project(api.client)
        run_id = await _awaiting_run(project_id)
        at = _tomorrow()

        resp = await _schedule(api, project_id, at)

        assert resp.status_code == 200
        state, scheduled_at = await _run_state(run_id)
        assert state == "scheduled"
        assert scheduled_at is not None
        assert scheduled_at.replace(tzinfo=UTC) == at
        (event,) = await _state_events(run_id)
        assert event[PAYLOAD_REASON] == "site_scheduled"
        assert event[PAYLOAD_DETAIL] == when_label(at)
        assert await _stored(project_id) is None
        status = await api.client.get(
            f"/api/carousels/{project_id}/publish/instagram/status"
        )
        assert (
            datetime.fromisoformat(status.json()["scheduled_at"]).replace(tzinfo=UTC)
            == at
        )

    # Scenario: Cancel a run's schedule from the site
    @pytest.mark.asyncio
    async def test_site_cancel_puts_the_run_back(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        run_id = await _awaiting_run(project_id)
        await _schedule(api, project_id, _tomorrow())

        resp = await api.client.delete(
            f"/api/carousels/{project_id}/publish/instagram/schedule"
        )

        assert resp.status_code == 204
        assert await _run_state(run_id) == ("awaiting_owner", None)
        reasons = [event[PAYLOAD_REASON] for event in await _state_events(run_id)]
        assert reasons == ["site_scheduled", "site_unscheduled"]
