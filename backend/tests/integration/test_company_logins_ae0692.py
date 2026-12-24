"""A company's own users reach the company's studio and nothing else.

Gherkin: tests/features/company_logins_ae0692.feature
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.routing import APIRoute
from httpx import AsyncClient

from rag_backend.api.dependencies.company_choice import MEMBER_PATHS, OWNER_PATHS
from rag_backend.domain.models import User, UserRole
from rag_backend.infrastructure.auth import create_access_token
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import UserCompanyModel, UserModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_USERS = "/api/admin/users"
_BODY = {
    "topic": "Quem recebe o seguro",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_NOT_HERE = "not_available_in_company"
_NOT_SERVED = "company_not_served_here"
_OTHER_COMPANY = "seguros-de-vida"
_CREDENTIAL = "a-long-enough-credential"


@pytest.fixture
def companies(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The personal deployment, which also serves the test company."""
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _admin() -> dict[str, str]:
    name = f"admin-{uuid4().hex[:8]}@integration.test"
    return auth_headers_for(await create_test_user(name, UserRole.ADMIN))


async def _member(company: str = TEST_COMPANY) -> User:
    """A user of ``company``, past the first change of password."""
    async with get_session_maker()() as session:
        model = UserModel(
            email=f"member-{uuid4().hex[:8]}@integration.test",
            full_name="Member",
            hashed_password="not-used-in-tests",
            role=UserRole.EDITOR.value,
            company=UserCompanyModel(company_key=company),
        )
        session.add(model)
        await session.commit()
        return model.to_entity()


def _signed_in(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(get_settings(), user)}"}


async def _carousel(company: str | None, owner: User | None = None) -> str:
    async with get_session_maker()() as session:
        row = CarouselProjectModel(
            topic="t",
            audience="a",
            niche="n",
            business_profile_key=company,
            owner_id=str(owner.id) if owner else None,
        )
        session.add(row)
        await session.commit()
        return str(row.id)


# Scenario: Creating a company's user
async def test_a_companys_user_signs_in_to_the_companys_studio(
    client: AsyncClient, companies: None
) -> None:
    email = "ana@example.com"
    body = {
        "email": email,
        "full_name": "Ana",
        "password": _CREDENTIAL,
        "company": TEST_COMPANY,
    }
    client.headers.update(await _admin())
    created = await client.post(_USERS, json=body)
    assert created.status_code == 201, created.text
    listed = {u["email"]: u for u in (await client.get(_USERS)).json()["items"]}
    assert listed[email]["company"] == TEST_COMPANY
    assert all(u["company"] is None for e, u in listed.items() if e != email)

    login = {"email": email, "password": _CREDENTIAL}
    token = await client.post("/api/auth/token", json=login)
    client.headers["Authorization"] = f"Bearer {token.json()['access_token']}"
    early = await client.get("/api/business-profile")
    assert early.json()["code"] == "password_change_required"
    changed = await client.post(
        "/api/auth/change-password",
        json={"current_password": _CREDENTIAL, "new_password": f"{_CREDENTIAL}-2"},
    )
    assert changed.status_code == 204, changed.text
    client.headers["Authorization"] = f"Bearer {changed.cookies['access_token']}"
    profile = await client.get("/api/business-profile")
    assert profile.json()["key"] == TEST_COMPANY
    carousel = await client.post(_URL, json=_BODY)
    assert carousel.status_code == 201, carousel.text
    assert carousel.json()["business_profile_key"] == TEST_COMPANY


# Scenario: A company that is not served
@pytest.mark.parametrize("key", ["pedro", _OTHER_COMPANY, "nobody", ""])
async def test_no_user_is_created_for_a_company_not_served(
    client: AsyncClient, companies: None, key: str
) -> None:
    client.headers.update(await _admin())
    body = {"email": "x@example.com", "full_name": "Xis", "company": key}
    refused = await client.post(_USERS, json=body)
    assert refused.status_code == 422, refused.text
    assert refused.json()["code"] == "company_unknown"
    assert "x@example.com" not in (await client.get(_USERS)).text


# Scenario: A company's user is never an administrator
async def test_a_companys_user_is_never_an_administrator(
    client: AsyncClient, companies: None
) -> None:
    client.headers.update(await _admin())
    body = {
        "email": "x@example.com",
        "full_name": "Xis",
        "role": "admin",
        "company": TEST_COMPANY,
    }
    created = await client.post(_USERS, json=body)
    promoted = await client.patch(
        f"{_USERS}/{(await _member()).id}", json={"role": "admin"}
    )
    for refused in (created, promoted):
        assert refused.status_code == 409, refused.text
        assert refused.json()["code"] == "company_admin"


# Scenario: Colleagues share the company's carousels
async def test_colleagues_share_the_companys_carousels(
    client: AsyncClient, companies: None
) -> None:
    client.headers.update(_signed_in(await _member()))
    made = str((await client.post(_URL, json=_BODY)).json()["id"])
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, made)
        assert row is not None
        row.phase_status = "awaiting_human"
        await session.commit()
    client.headers.update(_signed_in(await _member()))

    assert made in (await client.get(_URL)).text
    assert made in (await client.get("/api/workflow-board")).text
    assert (await client.get(f"{_URL}/{made}")).status_code == 200
    assert (await client.get(f"{_URL}/{made}/workflow")).status_code != 403
    assert (await client.delete(f"{_URL}/{made}")).status_code == 403
    assert (await client.post(f"{_URL}/{made}/archive")).status_code == 200


def _carousel_routes(client: AsyncClient) -> list[tuple[str, str]]:
    """Every method and path that names a carousel in its path."""
    app = client._transport.app  # type: ignore[attr-defined]
    return [
        (method, route.path)
        for route in app.routes
        if isinstance(route, APIRoute) and "{project_id}" in route.path
        for method in sorted(route.methods)
    ]


# Scenario: Another company's carousel
@pytest.mark.parametrize("company", [None, "pedro", _OTHER_COMPANY])
async def test_no_route_opens_another_companys_carousel(
    client: AsyncClient, companies: None, company: str | None
) -> None:
    member = await _member()
    client.headers.update(_signed_in(member))
    for owner in (None, member):
        other = await _carousel(company, owner)
        assert other not in (await client.get(_URL)).text
        assert other not in (await client.get("/api/workflow-board")).text
        for method, path in _carousel_routes(client):
            named = path.replace("{project_id}", other)
            url = named.replace("{", "").replace("}", "")
            response = await client.request(method, url)
            assert response.status_code in {403, 404}, (method, path, response.text)
    for path in (
        f"/api/content/{other}/lock?content_type=carousel",
        f"{_URL}/{other.replace('-', '')}",
        f"{_URL}/{other.upper()}",
    ):
        method = "DELETE" if "lock" in path else "GET"
        assert (await client.request(method, path)).status_code == 404, path


# Scenario: Everything else is closed
async def test_every_path_outside_the_studio_is_refused(
    client: AsyncClient, companies: None
) -> None:
    client.headers.update(_signed_in(await _member()))
    app = client._transport.app  # type: ignore[attr-defined]
    routes = [route for route in app.routes if isinstance(route, APIRoute)]
    open_to_members = 0
    for route in routes:
        path = route.path
        inside = any(path == p or path.startswith(f"{p}/") for p in MEMBER_PATHS)
        owners = any(path == p or path.startswith(f"{p}/") for p in OWNER_PATHS)
        if path.startswith("/api/auth/") or (inside and not owners):
            open_to_members += 1
            continue
        url = re.sub(r"\{\w+:int\}", "1", path)
        url = re.sub(r"\{\w+:uuid\}", str(uuid4()), url)
        url = re.sub(r"[{}]", "", url)
        for method in route.methods:
            response = await client.request(method, url)
            assert response.status_code == 403, (method, path, response.text)
            if method != "HEAD":
                assert response.json()["code"] == _NOT_HERE, (method, path)
    assert 0 < open_to_members < len(routes)


# Scenario: Choosing another company
async def test_a_choice_never_moves_a_companys_user(
    client: AsyncClient, companies: None
) -> None:
    client.headers.update(_signed_in(await _member()))
    for key in ("pedro", _OTHER_COMPANY, "nobody"):
        client.cookies.set("studio_company", key)
        profile = await client.get("/api/business-profile")
        assert profile.json()["key"] == TEST_COMPANY
    assert (await client.get("/api/business-profile/choices")).status_code == 403


# Scenario: The company is no longer served
@pytest.mark.parametrize("company", [TEST_COMPANY, "pedro"])
async def test_without_the_company_nothing_answers(
    client: AsyncClient, company: str
) -> None:
    client.headers.update(_signed_in(await _member(company)))
    for path in (_URL, "/api/business-profile", "/api/documents", "/api/personas"):
        response = await client.get(path)
        assert response.status_code == 403, response.text
        assert response.json()["code"] == _NOT_SERVED
    assert (await client.get("/api/auth/me")).status_code == 200


# Scenario: A session that does not name the company
async def test_a_token_without_the_company_is_refused(
    client: AsyncClient, companies: None
) -> None:
    member = await _member()
    owner = await create_test_user("outsider@integration.test", UserRole.EDITOR)
    claims_other = User(**{**vars_of(owner), "company_key": TEST_COMPANY})
    for headers in (auth_headers_for(member), _signed_in(claims_other)):
        client.headers.update(headers)
        for path in (f"{_URL}/{uuid4()}", "/api/personas", "/api/workflow-board"):
            assert (await client.get(path)).status_code == 401, path


def vars_of(user: User) -> dict[str, object]:
    """The constructor fields of ``user``."""
    names = ("id", "email", "full_name", "hashed_password", "role", "is_active")
    return {name: getattr(user, name) for name in names}


# Scenario: The installation's own users
async def test_the_installations_own_editor_is_as_before(
    client: AsyncClient, companies: None
) -> None:
    editor = await create_test_user("own-editor@integration.test", UserRole.EDITOR)
    client.headers.update(auth_headers_for(editor))
    body = {name: _BODY[name] for name in ("topic", "audience", "niche")}
    mine = str((await client.post(_URL, json=body)).json()["id"])
    company = str(await _carousel(TEST_COMPANY))
    assert (await client.get(f"{_URL}/{mine}")).status_code == 200
    assert (await client.get(f"{_URL}/{company}")).status_code == 403
    listed = (await client.get(_URL)).text
    assert mine in listed
    assert company not in listed
