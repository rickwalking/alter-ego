"""Who may schedule from the publish page, and the order due schedules are read in.

Gherkin: tests/features/site_publish_schedule.feature

Real: the app, the routes and their auth dependencies, the site schedule store on
the in-memory SQLite database of the shared ``api`` fixture.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from httpx import Response

from rag_backend.domain.models import UserRole
from rag_backend.modules.autopilot.domain.schedule_ports import DueScheduleQuery
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    SiteScheduleEntry,
)
from rag_backend.modules.autopilot.infrastructure.site_schedule_store import (
    SqlSiteScheduleStore,
)
from tests.integration.test_publish_api import (
    _auth_headers,
    _create_user,
    _seed_completed_project,
    _test_settings,
)
from tests.integration.test_site_publish_schedule_ae0643 import (
    _Api,
    _session,
    _stored,
    _tomorrow,
    api,
)

__all__ = ["_test_settings", "api"]

_AUTHORIZATION = "Authorization"


async def _every_action(api: _Api, project_id: str) -> list[Response]:
    base = f"/api/carousels/{project_id}/publish/instagram"
    return [
        await api.client.get(f"{base}/slots"),
        await api.client.put(
            f"{base}/schedule", json={"scheduled_at": _tomorrow().isoformat()}
        ),
        await api.client.delete(f"{base}/schedule"),
    ]


@pytest.mark.integration
class TestScheduleAuthorization:
    # Scenario: An anonymous caller cannot schedule
    @pytest.mark.asyncio
    async def test_anonymous_is_refused(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        del api.client.headers[_AUTHORIZATION]

        responses = await _every_action(api, project_id)

        assert [r.status_code for r in responses] == [401, 401, 401]
        assert await _stored(project_id) is None

    # Scenario: Another editor cannot schedule someone else's carousel
    @pytest.mark.asyncio
    async def test_another_editor_is_forbidden(self, api: _Api) -> None:
        project_id = await _seed_completed_project(api.client)
        other = await _create_user("other@example.com", UserRole.EDITOR)
        api.client.headers.update(_auth_headers(other))

        responses = await _every_action(api, project_id)

        assert [r.status_code for r in responses] == [403, 403, 403]
        assert await _stored(project_id) is None


@pytest.mark.integration
class TestDueOrder:
    # Scenario: Due schedules fire earliest first
    @pytest.mark.asyncio
    async def test_earliest_due_comes_first(self, api: _Api) -> None:
        later = await _seed_completed_project(api.client)
        earlier = await _seed_completed_project(api.client)
        now = datetime.now(UTC)
        async with _session() as session:
            store = SqlSiteScheduleStore(session)
            for project_id, minutes in ((later, 1), (earlier, 5)):
                await store.put(
                    SiteScheduleEntry(
                        project_id=project_id,
                        scheduled_at=now - timedelta(minutes=minutes),
                    )
                )
            await session.commit()
            due = await store.due(DueScheduleQuery(now=now, limit=1))

        assert [entry.project_id for entry in due] == [earlier]
