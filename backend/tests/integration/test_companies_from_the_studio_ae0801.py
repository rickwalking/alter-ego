"""A company is created by an invitation, with no code, file or deploy.

Gherkin: tests/features/companies_from_the_studio_ae0801.feature
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CompanyInvitationModel,
    StudioCompanyModel,
    UserModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.company_users import admin_headers
from tests.support.studio_company import (
    ACCEPT,
    ANSWERS,
    COMPANIES,
    LIMITS,
    PASSWORD,
    READ,
    accepted,
    headers_of,
    invited,
    new_email,
    no_request_limiter,
    studio_company,
)

pytestmark = pytest.mark.integration

_CAROUSELS = "/api/carousels"
_PROFILE = "/api/business-profile"
_CHOICES = "/api/business-profile/choices"
_ANSWERS = "/api/business-profile/answers"
_BODY = {
    "topic": "Fermento natural",
    "audience": "Iniciantes",
    "niche": "Pão",
    "content_mode": "educational",
}


@pytest.fixture(autouse=True)
def _quick(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _is(response: Response, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    assert response.json()["code"] == code


async def _snapshot(project_id: str) -> tuple[str | None, dict[str, dict[str, str]]]:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, project_id)
        assert row is not None
        assert row.business_profile_snapshot is not None
        return row.business_profile_key, row.business_profile_snapshot["profile"]


async def _count(model: type[UserModel] | type[StudioCompanyModel]) -> int:
    async with get_session_maker()() as session:
        return await session.scalar(select(func.count()).select_from(model)) or 0


# Scenario: A company is created without code
async def test_an_invited_person_gets_a_studio_of_their_own(
    client: AsyncClient,
) -> None:
    email = new_email()
    link = await invited(client, email)

    seen = await client.post(READ, json={"token": link["token"]})
    assert seen.status_code == 200, seen.text
    assert (seen.json()["name"], seen.json()["email"]) == ("Padaria", email)
    assert (await accepted(client, link["token"])).json() == {"email": email}

    entered = await client.post(
        "/api/auth/token", json={"email": email, "password": PASSWORD}
    )
    assert entered.status_code == 200, entered.text
    client.cookies.clear()
    person = await headers_of(email)
    profile = await client.get(_PROFILE, headers=person)
    assert profile.json()["key"] == link["key"]
    assert "Padaria do Zé" in profile.text
    assert "studio c-" not in profile.text

    created = await client.post(_CAROUSELS, json=_BODY, headers=person)
    assert created.status_code == 201, created.text
    key, frozen = await _snapshot(created.json()["id"])
    assert key == link["key"]
    assert frozen["identity"]["creator_name"] == "Padaria do Zé"
    other = await studio_company(client)
    path = f"{_CAROUSELS}/{created.json()['id']}"
    assert (await client.get(path, headers=person)).status_code == 200
    assert (await client.get(path, headers=other.headers)).status_code == 404


# Scenario: The link is used once
async def test_a_used_link_is_like_a_wrong_one(client: AsyncClient) -> None:
    link = await invited(client, new_email())
    assert (await accepted(client, link["token"])).status_code == 201
    users = await _count(UserModel)

    for token in (link["token"], "a" * 43):
        _is(await accepted(client, token), 404, "invitation_not_valid")
        read = await client.post(READ, json={"token": token})
        _is(read, 404, "invitation_not_valid")

    assert await _count(UserModel) == users


# Scenario: A link that no longer works
async def test_old_replaced_and_withdrawn_links_say_the_same(
    client: AsyncClient,
) -> None:
    owner = await admin_headers()
    old, replaced, withdrawn = [await invited(client, new_email()) for _ in range(3)]
    async with get_session_maker()() as session:
        await session.execute(
            update(CompanyInvitationModel)
            .where(CompanyInvitationModel.company_key == old["key"])
            .values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
        )
        await session.commit()
    path = f"{COMPANIES}/{replaced['key']}/invitation"
    renewed = await client.post(path, headers=owner)
    gone = await client.delete(
        f"{COMPANIES}/{withdrawn['key']}/invitation", headers=owner
    )
    assert (renewed.status_code, gone.status_code) == (200, 204)

    for link in (old, replaced, withdrawn):
        _is(await accepted(client, link["token"]), 404, "invitation_not_valid")
    assert (await accepted(client, renewed.json()["token"])).status_code == 201
    _is(await client.post(path, headers=owner), 409, "company_already_entered")
    _is(await client.delete(path, headers=owner), 409, "company_already_entered")
    unknown = await client.post(f"{COMPANIES}/c-nothing/invitation", headers=owner)
    _is(unknown, 404, "company_unknown")


# Scenario: The email has a user
async def test_an_email_with_a_user_is_refused_and_the_link_kept(
    client: AsyncClient,
) -> None:
    email = new_email()
    link = await invited(client, email)
    await create_test_user(email, UserRole.EDITOR)

    _is(await accepted(client, link["token"]), 409, "user_email_exists")

    assert await _count(StudioCompanyModel) == 0
    seen = await client.post(READ, json={"token": link["token"]})
    assert seen.status_code == 200, seen.text
    body = {"name": "Outra", "email": email, "limits": LIMITS}
    again = await client.post(COMPANIES, json=body, headers=await admin_headers())
    _is(again, 409, "user_email_exists")


# Scenario: Answers that cannot be used
@pytest.mark.parametrize(
    ("changed", "password"),
    [
        ({}, "curta"),
        ({"colors": {"main": "azul", "accent": "#ffffff"}}, PASSWORD),
        ({"handle": "com espaço"}, PASSWORD),
        ({"name": " "}, PASSWORD),
        ({"prompt_pack": "legacy"}, PASSWORD),
    ],
)
async def test_unusable_answers_leave_the_link_open(
    client: AsyncClient, changed: dict[str, object], password: str
) -> None:
    link = await invited(client, new_email())
    body = {
        "token": link["token"],
        "answers": {**ANSWERS, **changed},
        "password": password,
    }

    assert (await client.post(ACCEPT, json=body)).status_code == 422

    assert await _count(StudioCompanyModel) == 0
    assert (await accepted(client, link["token"])).status_code == 201


# Scenario: The studio is changed later
async def test_changed_answers_reach_new_carousels_only(client: AsyncClient) -> None:
    company = await studio_company(client)
    before = await client.post(_CAROUSELS, json=_BODY, headers=company.headers)
    answers = await client.get(_ANSWERS, headers=company.headers)
    assert answers.json() == ANSWERS

    changed = {**ANSWERS, "name": "Pão da Rua", "handle": None, "speaker": "person"}
    saved = await client.put(_ANSWERS, json=changed, headers=company.headers)
    assert (saved.status_code, saved.json()) == (200, changed)

    after = await client.post(_CAROUSELS, json=_BODY, headers=company.headers)
    names = [
        (await _snapshot(each.json()["id"]))[1]["identity"]["creator_name"]
        for each in (before, after)
    ]
    assert names == ["Padaria do Zé", "Pão da Rua"]
    assert before.json()["persona_id"] == after.json()["persona_id"]


# Scenario: The owner looks at a company
async def test_the_owner_works_in_a_company_and_apart_from_it(
    client: AsyncClient,
) -> None:
    company = await studio_company(client)
    client.headers.update(await admin_headers())
    choices = (await client.get(_CHOICES)).json()
    assert choices[0]["key"] == "pedro"
    assert {"key": company.key, "display_name": "Padaria do Zé"} in choices

    client.cookies.set("studio_company", company.key)
    assert (await client.get(_PROFILE)).json()["key"] == company.key
    assert (await client.get(_CAROUSELS)).status_code == 200
    assert (await client.get("/api/personas")).status_code == 403

    client.cookies.set("studio_company", "c-aaaaaaaaaaaa")
    _is(await client.get(_PROFILE), 403, "company_not_served_here")
    client.cookies.clear()
    for path in ("/api/personas", "/api/rubrics"):
        own = await client.get(path)
        assert own.status_code == 200, own.text
        assert "studio c-" not in own.text
    _is(await client.get(_ANSWERS), 409, "company_has_no_answers")


# Scenario: Only the owner manages companies
async def test_others_do_not_reach_the_companies(client: AsyncClient) -> None:
    company = await studio_company(client)
    editor = await create_test_user(new_email(), UserRole.EDITOR)
    for headers in (company.headers, auth_headers_for(editor)):
        answers = [
            await client.get(COMPANIES, headers=headers),
            await client.put(company.limits(), json=LIMITS, headers=headers),
            await client.post(COMPANIES, json={}, headers=headers),
            await client.get(_CHOICES, headers=headers),
        ]
        assert [each.status_code for each in answers] == [403] * 4
    client.headers.pop("Authorization")
    assert (await client.get(COMPANIES)).status_code == 401
