"""Publish an approved carousel of the autopilot through the HTTP route.

Gherkin: tests/features/publish_after_studio_approval_ae0766.feature and
tests/features/site_publish_schedule.feature

Real: the app, the route, the runs and claims on SQLite. Fake: Instagram.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from sqlalchemy import update

from rag_backend.domain.protocols import PublishResult
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.infrastructure.models import AutopilotRunModel
from tests.integration.test_publish_api import SAVED_CAPTION, _seed_completed_project
from tests.integration.test_site_publish_schedule_ae0643 import (
    _Api,
    _awaiting_run,
    _run_state,
    _schedule,
    _session,
    _test_settings,
    _tomorrow,
    api,
)

__all__ = ["_test_settings", "api"]


@contextmanager
def _instagram(api: _Api) -> Iterator[AsyncMock]:
    fake = AsyncMock()
    fake.publish_instagram = AsyncMock(
        return_value=PublishResult(status="published", post_id="IG_766")
    )
    api.container.instagram_publisher.override(fake)
    try:
        yield fake.publish_instagram
    finally:
        api.container.instagram_publisher.reset_override()


async def _run_in(project_id: str, state: str) -> UUID:
    run_id = await _awaiting_run(project_id)
    async with _session() as session:
        await session.execute(
            update(AutopilotRunModel)
            .where(AutopilotRunModel.id == run_id)
            .values(state=state)
        )
        await session.commit()
    return run_id


async def _publish(api: _Api, project_id: str):
    return await api.client.post(
        f"/api/carousels/{project_id}/publish/instagram",
        json={"caption": SAVED_CAPTION},
    )


@pytest.mark.integration
class TestPublishAfterStudioApproval:
    # Scenario: An approved carousel is published wherever its run stands
    @pytest.mark.parametrize(
        "state", ["awaiting_owner", "scheduled", "publish_failed", "expired"]
    )
    @pytest.mark.asyncio
    async def test_the_approved_carousel_is_posted(self, api: _Api, state: str) -> None:
        project_id = await _seed_completed_project(api.client)
        run_id = await _run_in(project_id, state)
        with _instagram(api) as posted:
            resp = await _publish(api, project_id)
        assert resp.status_code == 200, resp.text
        assert resp.json()["ig_post_id"] == "IG_766"
        assert [call.args[0] for call in posted.await_args_list] == [SAVED_CAPTION]
        assert (await _run_state(run_id))[0] == "published"
        async with _session() as session:
            project = await session.get(CarouselProjectModel, project_id)
            assert project is not None
            assert project.is_public

    # Scenario: A second press does not post twice
    @pytest.mark.asyncio
    async def test_a_second_press_answers_the_same_post(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        await _run_in(project_id, "awaiting_owner")
        with _instagram(api) as posted:
            await _publish(api, project_id)
            again = await _publish(api, project_id)
        assert again.status_code == 200
        assert again.json()["ig_post_id"] == "IG_766"
        assert posted.await_count == 1

    # Scenario: An approved carousel without a run is published as before
    @pytest.mark.asyncio
    async def test_without_a_run_it_is_posted(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        with _instagram(api) as posted:
            resp = await _publish(api, project_id)
        assert resp.status_code == 200
        assert posted.await_count == 1

    # Scenario: A run that is not the owner's to publish stays closed
    @pytest.mark.parametrize("state", ["reworking", "rejected"])
    @pytest.mark.asyncio
    async def test_a_closed_run_is_refused(self, api: _Api, state: str) -> None:
        project_id = await _seed_completed_project(api.client)
        run_id = await _run_in(project_id, state)
        with _instagram(api) as posted:
            resp = await _publish(api, project_id)
        assert resp.status_code == 409
        assert resp.json()["detail"] == "autopilot_run_not_publishing"
        assert posted.await_count == 0
        assert (await _run_state(run_id))[0] == state

    # Scenario: Schedule an approved carousel whose run ended without a post
    @pytest.mark.parametrize("state", ["expired", "publish_failed"])
    @pytest.mark.asyncio
    async def test_an_ended_run_is_scheduled_then_posted_now(
        self, api: _Api, state: str
    ) -> None:
        project_id = await _seed_completed_project(api.client)
        run_id = await _run_in(project_id, state)
        with _instagram(api) as posted:
            scheduled = await _schedule(api, project_id, _tomorrow())
            assert scheduled.status_code == 200, scheduled.text
            assert posted.await_count == 0
            kept, at = await _run_state(run_id)
            assert kept == "scheduled"
            assert at is not None
            assert (await _publish(api, project_id)).status_code == 200
        assert posted.await_count == 1
