"""The switch of a carousel and the default of a studio, over HTTP.

Gherkin: tests/features/dashboard_autopilot_ae0708.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CarouselAutopilotModel
from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.domain.gate import ProjectSpec
from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
    EditorialDriverConfig,
    InProcessEditorialDriver,
)
from tests.support.company_users import (
    admin_headers,
    company_user,
    signed_in,
    stored_carousel,
)
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_DEFAULT = "/api/studio-team/autopilot/default"
_CAROUSELS = "/api/carousels"
_BODY = {
    "topic": "Quem recebe",
    "audience": "Adultos",
    "niche": "Geral",
    "content_mode": "educational",
}
_ON = {"is_on": True}
_OFF = {"is_on": False}
_DEFAULT_OFF = {"is_on": False, "is_allowed": True}
_DEFAULT_ON = {"is_on": True, "is_allowed": True}
_LIMIT = 2


@pytest.fixture
def companies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    monkeypatch.setenv("COMPANY_DAILY_CAROUSEL_LIMIT", str(_LIMIT))
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


def _switch(project_id: str) -> str:
    return f"{_CAROUSELS}/{project_id}/autopilot"


async def _state(client: AsyncClient, project_id: str, headers: dict[str, str]) -> str:
    shown = await client.get(_switch(project_id), headers=headers)
    assert shown.status_code == 200, shown.text
    return str(shown.json()["state"])


async def _created(client: AsyncClient, headers: dict[str, str]) -> str:
    made = await client.post(_CAROUSELS, json=_BODY, headers=headers)
    assert made.status_code == 201, made.text
    return str(made.json()["id"])


# Scenario: New carousels follow their studio
# Scenario: A company added later has the autopilot
async def test_new_carousels_follow_the_default_of_their_own_studio(
    client: AsyncClient, companies: None
) -> None:
    added = signed_in(await company_user(NEW_COMPANY))
    other = signed_in(await company_user())
    for headers in (added, other, await admin_headers()):
        assert (await client.get(_DEFAULT, headers=headers)).json() == _DEFAULT_OFF
    before = await _created(client, added)

    saved = await client.put(_DEFAULT, json=_ON, headers=added)
    assert (saved.status_code, saved.json()) == (200, _DEFAULT_ON)

    assert await _state(client, before, added) == "off"
    assert await _state(client, await _created(client, added), added) == "on"
    assert await _state(client, await _created(client, other), other) == "off"
    for headers in (other, await admin_headers()):
        assert (await client.get(_DEFAULT, headers=headers)).json() == _DEFAULT_OFF
    refused = await client.post(_CAROUSELS, json=_BODY, headers=added)
    assert refused.status_code == 429

    turned_off = await client.put(_DEFAULT, json=_OFF, headers=added)
    assert turned_off.json() == _DEFAULT_OFF


# Scenario: Switching it off
async def test_the_switch_goes_on_and_off(client: AsyncClient, companies: None) -> None:
    member = await company_user(NEW_COMPANY)
    headers = signed_in(member)
    project_id = await stored_carousel(NEW_COMPANY, member)
    assert await _state(client, project_id, headers) == "off"
    turned = await client.put(_switch(project_id), json=_ON, headers=headers)
    shown = turned.json()
    assert (turned.status_code, shown["state"]) == (200, "on")
    assert (shown["reason"], shown["detail"]) == (None, "")
    workflow = await client.get(f"{_CAROUSELS}/{project_id}", headers=headers)
    assert (shown["phase"], shown["phase_status"]) == tuple(
        workflow.json()[key] for key in ("current_phase", "phase_status")
    )
    await client.put(_switch(project_id), json=_OFF, headers=headers)
    assert await _state(client, project_id, headers) == "off"


# Scenario: A carousel of another studio is refused
async def test_another_studios_carousel_is_refused(
    client: AsyncClient, companies: None
) -> None:
    member = await company_user(NEW_COMPANY)
    project_id = await stored_carousel(NEW_COMPANY, member)
    stranger = signed_in(await company_user())
    for project in (project_id, str(uuid4())):
        read = await client.get(_switch(project), headers=stranger)
        turned = await client.put(_switch(project), json=_ON, headers=stranger)
        assert (read.status_code, turned.status_code) in {(403, 403), (404, 404)}
    anonymous = {"Authorization": ""}
    assert (await client.put(_DEFAULT, json=_ON, headers=anonymous)).status_code == 401
    assert (await client.get(_DEFAULT, headers=anonymous)).status_code == 401
    assert await _switches() == 0


async def test_only_the_switch_is_accepted(
    client: AsyncClient, companies: None
) -> None:
    headers = signed_in(await company_user())
    body = {**_ON, "company": NEW_COMPANY}
    assert (await client.put(_DEFAULT, json=body, headers=headers)).status_code == 422


# Scenario: The owner's autopilot keeps its carousels
async def test_the_owners_autopilot_does_not_follow_the_default(
    client: AsyncClient, companies: None
) -> None:
    owner = await admin_headers()
    await client.put(_DEFAULT, json=_ON, headers=owner)
    async with get_session_maker()() as session:
        driver = InProcessEditorialDriver(
            EditorialDriverConfig(
                session=session,
                engine_factory=lambda: None,
                clock=SystemClock(),
                stale_after_seconds=1,
            )
        )
        await driver.create_project(
            ProjectSpec(
                topic="t",
                audience="a",
                niche="n",
                brief="b",
                sources=(),
                owner_user_id="",
            )
        )
        await session.commit()
    assert await _switches() == 0


async def _switches() -> int:
    async with get_session_maker()() as session:
        rows = select(func.count()).select_from(CarouselAutopilotModel)
        return await session.scalar(rows) or 0
