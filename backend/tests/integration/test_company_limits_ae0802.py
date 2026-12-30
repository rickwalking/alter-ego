"""The owner says what each company may use, and sees what it used.

Gherkin: tests/features/company_limits_ae0802.feature
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient, Response

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.business_profile import company_chosen, company_member
from rag_backend.modules.studio_companies import (
    LimitReachedError,
    take_picture_request,
    take_request,
)
from tests.support.company_users import admin_headers
from tests.support.studio_company import (
    COMPANIES,
    LIMITS,
    Made,
    invited,
    new_email,
    no_request_limiter,
    studio_company,
)

pytestmark = pytest.mark.integration

_CAROUSELS = "/api/carousels"
_BODY = {
    "topic": "Fermento natural",
    "audience": "Iniciantes",
    "niche": "Pão",
    "content_mode": "educational",
}
_DEFAULT = "/api/studio-team/autopilot/default"
_ALL = f"{COMPANIES}/all/limits"
_NOTHING = {"carousels": 0, "carousels_in_month": 0, "images": 0, "requests": 0}


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


async def _create(client: AsyncClient, company: Made) -> Response:
    return await client.post(_CAROUSELS, json=_BODY, headers=company.headers)


async def _set(client: AsyncClient, path: str, **limits: object) -> Response:
    return await client.put(
        path, json={**LIMITS, **limits}, headers=await admin_headers()
    )


async def _seen(client: AsyncClient) -> dict[str, dict[str, object]]:
    answer = await client.get(COMPANIES, headers=await admin_headers())
    assert answer.status_code == 200, answer.text
    body = answer.json()
    return {
        **{each["key"]: each for each in body["companies"]},
        **{each["key"]: each for each in body["waiting"]},
        "all": body["together"],
    }


def _refused(response: Response, code: str, limit: int) -> None:
    assert response.status_code == 429, response.text
    assert response.json() == {"detail": code, "code": code, "limit": limit}


async def _ask(company: Made, *, picture: bool = False) -> None:
    take = take_picture_request if picture else take_request
    async with get_session_maker()() as session:
        with company_member(company.key):
            await take(session)
        await session.commit()


# Scenario: The owner sees what each company used
async def test_the_owner_sees_people_numbers_and_invitations(
    client: AsyncClient,
) -> None:
    company = await studio_company(client)
    email = new_email()
    waiting = await invited(client, email, carousels_per_day=5)
    assert (await _create(client, company)).status_code == 201
    await _ask(company)

    seen = await _seen(client)

    used = {**_NOTHING, "carousels": 1, "carousels_in_month": 1, "requests": 1}
    mine = seen[company.key]
    assert (mine["used"], mine["limits"]) == (used, LIMITS)
    assert (mine["name"], mine["people"]) == ("Padaria do Zé", 1)
    assert mine["since"] is not None
    assert len(mine["palette"]) == 4
    assert seen["all"]["used"] == used
    assert seen["all"]["limits"]["carousels_per_day"] == 15
    assert seen[waiting["key"]]["email"] == email
    assert seen[waiting["key"]]["limits"] == {**LIMITS, "carousels_per_day": 5}


# Scenario: Limits per day and per month
@pytest.mark.parametrize(
    ("limit", "code"),
    [
        ("carousels_per_day", "company_daily_limit_reached"),
        ("carousels_per_month", "company_monthly_limit_reached"),
    ],
)
async def test_the_next_one_is_refused_with_the_limit(
    client: AsyncClient, limit: str, code: str
) -> None:
    company = await studio_company(client, **{limit: 1})
    assert (await _create(client, company)).status_code == 201

    _refused(await _create(client, company), code, 1)

    assert (await _seen(client))[company.key]["used"]["carousels"] == 1


# Scenario: All companies together
async def test_the_ceiling_of_all_counts_every_company(client: AsyncClient) -> None:
    first, second = [await studio_company(client) for _ in range(2)]
    assert (await _set(client, _ALL, carousels_per_day=1)).status_code == 200
    assert (await _create(client, first)).status_code == 201

    _refused(await _create(client, second), "companies_limit_reached", 1)

    assert (await _seen(client))[second.key]["used"] == _NOTHING


# Scenario: Changed limits count at once
async def test_a_raised_limit_counts_at_once(client: AsyncClient) -> None:
    company = await studio_company(client, carousels_per_day=0)
    _refused(await _create(client, company), "company_daily_limit_reached", 0)

    raised = await _set(client, company.limits(), carousels_per_day=None)

    assert raised.status_code == 200, raised.text
    assert (await _create(client, company)).status_code == 201


# Scenario: A paused company
async def test_a_paused_company_keeps_everything(client: AsyncClient) -> None:
    company = await studio_company(client)
    made = (await _create(client, company)).json()["id"]
    await _set(client, company.limits(), paused=True)

    refused = await client.get(_CAROUSELS, headers=company.headers)
    assert refused.status_code == 403, refused.text
    assert refused.json()["code"] == "company_paused"
    own = await client.get("/api/auth/me", headers=company.headers)
    assert own.status_code == 200, own.text
    client.cookies.set("studio_company", company.key)
    opened = await client.get(f"{_CAROUSELS}/{made}", headers=await admin_headers())
    assert opened.status_code == 200, opened.text
    client.cookies.clear()

    await _set(client, company.limits(), paused=False)
    listed = await client.get(_CAROUSELS, headers=company.headers)
    assert [each["id"] for each in listed.json()["items"]] == [made]


# Scenario: The most people
async def test_a_full_company_takes_nobody_else(client: AsyncClient) -> None:
    company = await studio_company(client, people=2)
    owner = await admin_headers()

    async def add() -> Response:
        body = {
            "email": new_email(),
            "full_name": "Mais Uma",
            "role": UserRole.EDITOR.value,
            "company": company.key,
        }
        return await client.post("/api/admin/users", json=body, headers=owner)

    assert (await add()).status_code == 201
    refused = await add()
    assert refused.status_code == 409, refused.text
    assert refused.json()["code"] == "company_people_limit_reached"


# Scenario: The autopilot is not allowed
async def test_the_autopilot_waits_for_the_owner(client: AsyncClient) -> None:
    company = await studio_company(client)
    project = (await _create(client, company)).json()["id"]
    switch = f"/api/carousels/{project}/autopilot"
    seen = await client.get(_DEFAULT, headers=company.headers)
    assert seen.json() == {"is_on": False, "is_allowed": False}

    for path in (switch, _DEFAULT):
        on = await client.put(path, json={"is_on": True}, headers=company.headers)
        assert on.status_code == 409, on.text
        assert on.json()["code"] == "company_autopilot_not_allowed"
        off = await client.put(path, json={"is_on": False}, headers=company.headers)
        assert off.status_code == 200, off.text

    await _set(client, company.limits(), autopilot=True)
    allowed = await client.put(_DEFAULT, json={"is_on": True}, headers=company.headers)
    assert allowed.json() == {"is_on": True, "is_allowed": True}
    await _set(client, company.limits(), autopilot=False)
    after = await client.get(_DEFAULT, headers=company.headers)
    assert after.json() == {"is_on": False, "is_allowed": False}


# Scenario: Pictures count as pictures and as requests
@pytest.mark.parametrize(
    ("limit", "code"),
    [
        ("images_per_day", "company_image_limit_reached"),
        ("requests_per_day", "company_request_limit_reached"),
    ],
)
async def test_a_picture_takes_both_places_or_none(
    client: AsyncClient, limit: str, code: str
) -> None:
    company = await studio_company(client, **{limit: 1})
    await _ask(company, picture=True)

    with pytest.raises(LimitReachedError) as refused:
        await _ask(company, picture=True)

    assert (refused.value.code, refused.value.limit) == (code, 1)
    used = (await _seen(client))[company.key]["used"]
    assert used == {**_NOTHING, "images": 1, "requests": 1}


# Scenario: The owner is never counted
async def test_the_owner_is_not_counted(client: AsyncClient) -> None:
    company = await studio_company(client, carousels_per_day=0, requests_per_day=0)
    headers = await admin_headers()
    async with get_session_maker()() as session:
        with company_chosen(company.key):
            await take_request(session)
            await take_picture_request(session)
        await take_request(session)
        await session.commit()
    client.cookies.set("studio_company", company.key)

    made = await client.post(_CAROUSELS, json=_BODY, headers=headers)

    assert made.status_code == 201, made.text
    client.cookies.clear()
    seen = await _seen(client)
    assert (seen[company.key]["used"], seen["all"]["used"]) == (_NOTHING, _NOTHING)


# Scenario: Limits that make no sense
async def test_limits_that_make_no_sense_are_refused(client: AsyncClient) -> None:
    company = await studio_company(client)
    for wrong in ({"people": -1}, {"images_per_day": 10_001}, {"extra": 1}):
        assert (await _set(client, company.limits(), **wrong)).status_code == 422
    unknown = await _set(client, f"{COMPANIES}/c-aaaaaaaaaaaa/limits")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "company_unknown"
    assert (await _seen(client))[company.key]["limits"] == LIMITS
