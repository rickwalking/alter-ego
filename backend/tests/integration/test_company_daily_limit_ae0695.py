"""A company's users create a limited number of carousels a day.

Gherkin: tests/features/company_daily_limit_ae0695.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CompanyUsageModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.studio_companies.domain.limits import Period, Used
from rag_backend.modules.studio_companies.infrastructure.usage import (
    Places,
    count_one,
)
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_BODY = {
    "topic": "Quem recebe o seguro",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_REFUSED = "company_daily_limit_reached"
_LIMIT = 2
_TABLE = "company_usage"


def _serve(monkeypatch: pytest.MonkeyPatch, limit: int) -> None:
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    monkeypatch.setenv("COMPANY_DAILY_CAROUSEL_LIMIT", str(limit))
    get_settings.cache_clear()


@pytest.fixture
def limited(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The personal deployment with one company and two carousels a day."""
    _serve(monkeypatch, _LIMIT)
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _create(client: AsyncClient, headers: dict[str, str]) -> Response:
    return await client.post(_URL, json=_BODY, headers=headers)


async def _stored() -> int:
    async with get_session_maker()() as session:
        rows = select(func.count()).select_from(CarouselProjectModel)
        return await session.scalar(rows) or 0


async def _use_up(day: date) -> None:
    async with get_session_maker()() as session:
        session.add(
            CompanyUsageModel(
                company_key=TEST_COMPANY,
                kind=Used.CAROUSELS.value,
                starts_on=day,
                used=_LIMIT,
            )
        )
        await session.commit()


def _today() -> date:
    return Period.at(datetime.now(UTC)).day


# Scenario: The limit is shared by the company's users
async def test_the_companys_users_share_the_limit(
    client: AsyncClient, limited: None
) -> None:
    people = [signed_in(await company_user()) for _ in range(_LIMIT)]
    for headers in people:
        assert (await _create(client, headers)).status_code == 201

    refused = await _create(client, people[0])

    assert refused.status_code == 429, refused.text
    assert refused.json() == {"detail": _REFUSED, "code": _REFUSED, "limit": _LIMIT}
    assert await _stored() == _LIMIT


# Scenario: Deleting does not give a place back
async def test_a_deleted_carousel_still_counts(
    client: AsyncClient, limited: None
) -> None:
    headers = signed_in(await company_user())
    made = [await _create(client, headers) for _ in range(_LIMIT)]
    gone = await client.delete(f"{_URL}/{made[0].json()['id']}", headers=headers)
    assert gone.status_code < 300, gone.text

    assert (await _create(client, headers)).status_code == 429


# Scenario: A request that stores no carousel
async def test_a_refused_request_takes_no_place(
    client: AsyncClient, limited: None
) -> None:
    headers = signed_in(await company_user())
    body = {**_BODY, "content_mode": "pov", "pov_thesis": "Uma tese bem clara"}
    refused = await client.post(_URL, json=body, headers=headers)
    assert refused.status_code == 422, refused.text

    created = [(await _create(client, headers)).status_code for _ in range(_LIMIT)]
    assert created == [201] * _LIMIT


# Scenario: The next day
async def test_yesterdays_carousels_do_not_count(
    client: AsyncClient, limited: None
) -> None:
    await _use_up(_today() - timedelta(days=1))

    created = await _create(client, signed_in(await company_user()))

    assert created.status_code == 201, created.text


# Scenario: The next day
@pytest.mark.parametrize(
    ("hour", "day"), [(2, date(2026, 12, 24)), (3, date(2026, 12, 25))]
)
def test_the_day_changes_at_midnight_in_sao_paulo(hour: int, day: date) -> None:
    assert Period.at(datetime(2026, 12, 25, hour, 59, tzinfo=UTC)).day == day


# Scenario: Administrators and the owner's studio
async def test_administrators_and_the_owners_studio_are_not_limited(
    client: AsyncClient, limited: None
) -> None:
    await _use_up(_today())
    editor = await create_test_user("owner-editor@integration.test", UserRole.EDITOR)
    own = {name: text for name, text in _BODY.items() if name != "content_mode"}
    stored = await client.post(_URL, json=own, headers=auth_headers_for(editor))
    assert stored.status_code == 201, stored.text

    client.cookies.set("studio_company", TEST_COMPANY)
    created = await _create(client, await admin_headers())

    assert created.status_code == 201, created.text
    assert created.json()["business_profile_key"] == TEST_COMPANY


# Scenario: No carousels at all
async def test_a_limit_of_zero_allows_none(
    client: AsyncClient, limited: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _serve(monkeypatch, 0)

    assert (await _create(client, signed_in(await company_user()))).status_code == 429
    assert await _stored() == 0


async def _take(engine: AsyncEngine) -> bool:
    async with AsyncSession(engine) as session:
        taken = await count_one(
            session, Places(TEST_COMPANY, Used.CAROUSELS, _today(), _LIMIT)
        )
        await asyncio.sleep(0.05)
        await session.commit()
        return taken


# Scenario: Two requests for the last place
@requires_postgres
async def test_requests_at_once_cannot_share_the_last_place() -> None:
    async with isolated_schema([_TABLE]) as engine:
        taken = await asyncio.gather(*(_take(engine) for _ in range(_LIMIT + 3)))

    assert sorted(taken) == [False] * 3 + [True] * _LIMIT
