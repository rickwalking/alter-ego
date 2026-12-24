"""Ways around the company gate that a security review tried.

Gherkin: tests/features/company_logins_ae0692.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi import HTTPException
from httpx import AsyncClient, Response

from rag_backend.api.dependencies import company_choice
from rag_backend.api.dependencies.reviewers import validate_reviewer_user
from rag_backend.domain.models import User, UserRole
from rag_backend.infrastructure.auth import create_access_token
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    BlogPostModel,
    CarouselCreatorAssetModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import company_member
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.company_users import (
    admin_headers,
    company_user,
    signed_in,
    stored_carousel,
)
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_OWNERS = (
    "/api/personas",
    "/api/documents",
    "/api/rubrics",
    "/api/conversations",
    "/api/content-calendar",
    "/api/palettes",
    "/api/blog-posts",
    "/api/editorial-analytics",
)
_REVIEW = "/api/notifications/assign-review"


@pytest.fixture(autouse=True)
def companies(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The personal deployment, which also serves the test company."""
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


def _without_ids(response: Response, *ids: str) -> tuple[int, str]:
    """What an answer says, apart from the id that was asked for."""
    text = response.text
    for one in ids:
        text = text.replace(one, "")
    return response.status_code, text


async def _owners_post(owner: User) -> str:
    async with get_session_maker()() as session:
        post = BlogPostModel(title="t", slug=uuid4().hex, author_id=str(owner.id))
        session.add(post)
        await session.commit()
        return str(post.id)


async def _owners_photo(owner: User) -> str:
    async with get_session_maker()() as session:
        photo = CarouselCreatorAssetModel(
            owner_id=str(owner.id),
            content_sha256=uuid4().hex,
            media_type="image/png",
            width=1,
            height=1,
            relative_path="a.png",
        )
        session.add(photo)
        await session.commit()
        return str(photo.id)


# Scenario: An unusual sign-in header
@pytest.mark.parametrize(
    "template",
    [
        b"Bearer  %s",
        b"Bearer \t%s",
        b"Bearer \xa0%s",
        b"Bearer %s\xa0",
        b"Bearer %s ",
        b"bearer   %s",
        b" BEARER  %s",
        b"Bearer\t%s",
    ],
)
async def test_no_header_opens_the_owners_studio(
    client: AsyncClient, template: bytes
) -> None:
    token = create_access_token(get_settings(), await company_user())
    client.headers.pop("Authorization")
    header = {b"Authorization": template % token.encode()}
    for path in _OWNERS:
        response = await client.get(path, headers=header)
        assert response.status_code in {401, 403}, (path, response.text)
    profile = await client.get("/api/business-profile", headers=header)
    assert profile.status_code == 401 or profile.json()["key"] == TEST_COMPANY
    for company in (None, "seguros-de-vida"):
        other = await stored_carousel(company)
        url = f"{_URL}/{other}/strategy?name=intro_hero"
        response = await client.put(url, headers=header)
        assert response.status_code in {401, 404}, response.text


# Scenario: A request the company gate did not bind
async def test_an_unbound_request_never_reaches_the_owners_studio(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    member = await company_user()
    client.headers.update(signed_in(member))
    monkeypatch.setattr(company_choice, "session_payload", lambda _connection: None)
    mine = await stored_carousel(TEST_COMPANY, member)
    for path in (*_OWNERS, "/api/workflow-board", f"{_URL}/{mine}/workflow/state"):
        response = await client.get(path)
        assert response.status_code == 401, (path, response.text)
    assert mine not in (await client.get(_URL)).text
    assert (await client.get("/api/auth/me")).status_code == 200


# Scenario: The best times to post
async def test_the_owners_audience_is_not_shown(client: AsyncClient) -> None:
    member = await company_user()
    client.headers.update(signed_in(member))
    mine = await stored_carousel(TEST_COMPANY, member)
    refused = await client.get(f"{_URL}/{mine}/publish/instagram/slots")
    assert refused.status_code == 409, refused.text
    assert "days" not in refused.json()


# Scenario: A reviewer from elsewhere
async def test_a_company_names_only_its_own_people_as_reviewers(
    client: AsyncClient,
) -> None:
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    member = await company_user()
    client.headers.update(signed_in(member))
    mine = await stored_carousel(TEST_COMPANY, member)
    body = {"content_id": mine, "content_type": "carousel", "title": "t"}
    answers = {
        who: _without_ids(
            await client.post(_REVIEW, json={**body, "reviewer_id": who}), who
        )
        for who in (str(owner.id), str(uuid4()))
    }
    of_owner, of_nobody = answers.values()
    assert of_owner == of_nobody
    assert of_owner[0] == 400


# Scenario: A reviewer from elsewhere
async def test_a_companys_carousel_goes_to_its_people_or_an_administrator(
    client: AsyncClient,
) -> None:
    admin = await create_test_user("owner@integration.test", UserRole.ADMIN)
    editor = await create_test_user("staff@integration.test", UserRole.EDITOR)
    colleague, stranger = await company_user(), await company_user("seguros-de-vida")
    async with get_session_maker()() as session:
        for accepted in (colleague, admin):
            await validate_reviewer_user(session, str(accepted.id), TEST_COMPANY)
        for refused in (editor, stranger):
            with pytest.raises(HTTPException):
                await validate_reviewer_user(session, str(refused.id), TEST_COMPANY)
        with company_member(TEST_COMPANY), pytest.raises(HTTPException):
            await validate_reviewer_user(session, str(admin.id), TEST_COMPANY)


# Scenario: A reviewer from elsewhere
@pytest.mark.parametrize("chosen", [None, TEST_COMPANY])
async def test_the_owner_cannot_hand_a_post_to_a_companys_user(
    client: AsyncClient, chosen: str | None
) -> None:
    owner = await create_test_user("owner@integration.test", UserRole.EDITOR)
    post, member = await _owners_post(owner), await company_user()
    body = {"content_id": post, "content_type": "blog_post", "title": "t"}
    client.headers.update(await admin_headers())
    if chosen:
        client.cookies.set("studio_company", chosen)
    refused = await client.post(_REVIEW, json={**body, "reviewer_id": str(member.id)})
    accepted = await client.post(_REVIEW, json={**body, "reviewer_id": str(owner.id)})
    assert refused.status_code == 400, refused.text
    assert accepted.status_code == 200, accepted.text


# Scenario: Whether something of the owner exists
async def test_a_blog_post_answers_like_an_unknown_id(client: AsyncClient) -> None:
    owner = await create_test_user("owner@integration.test", UserRole.EDITOR)
    post, unknown = await _owners_post(owner), str(uuid4())
    client.headers.update(signed_in(await company_user()))
    for path in (
        "/api/content/{}/lock?content_type=blog_post",
        "/api/workflow-audit/blog_post/{}",
    ):
        real = _without_ids(await client.get(path.format(post)), post)
        assert real == _without_ids(await client.get(path.format(unknown)), unknown)
        assert real[0] == 404


# Scenario: Whether something of the owner exists
async def test_a_photo_answers_like_an_unknown_id(client: AsyncClient) -> None:
    owner = await create_test_user("owner@integration.test", UserRole.EDITOR)
    photo, unknown = await _owners_photo(owner), str(uuid4())
    member = await company_user()
    client.headers.update(signed_in(member))
    mine = await stored_carousel(TEST_COMPANY, member)
    body = {
        "topic": "Quem recebe o seguro",
        "audience": "Adultos",
        "niche": "Seguros",
        "content_mode": "pov",
        "pov_thesis": "Uma tese bem clara",
        "pov_personal_proof": "Uma prova pessoal",
    }
    created = [
        _without_ids(await client.post(_URL, json={**body, "hook_asset_id": one}), one)
        for one in (photo, unknown)
    ]
    bound = [
        _without_ids(
            await client.put(
                f"{_URL}/{mine}/hook-photo", json={"creator_asset_id": one}
            ),
            one,
        )
        for one in (photo, unknown)
    ]
    assert created[0] == created[1]
    assert bound[0] == bound[1]
    assert {created[0][0], bound[0][0]} == {403}


# Scenario: Another layout for someone else's carousel
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_an_editor_changes_only_their_own_layout(
    client: AsyncClient, company: str | None
) -> None:
    author = await create_test_user("author@integration.test", UserRole.EDITOR)
    other = await create_test_user("other@integration.test", UserRole.EDITOR)
    carousel = await stored_carousel(company, author)
    url = f"{_URL}/{carousel}/strategy?name=intro_hero"
    refused = await client.put(url, headers=auth_headers_for(other))
    assert refused.status_code == 403, refused.text


# Scenario: Another layout for someone else's carousel
async def test_an_assigned_reviewer_still_changes_the_layout(
    client: AsyncClient,
) -> None:
    author = await create_test_user("author@integration.test", UserRole.EDITOR)
    reviewer = await create_test_user("other@integration.test", UserRole.EDITOR)
    carousel = await stored_carousel(None, author)
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, carousel)
        assert row is not None
        row.assigned_reviewer_id = str(reviewer.id)
        await session.commit()
    url = f"{_URL}/{carousel}/strategy?name=intro_hero"
    answer = await client.put(url, headers=auth_headers_for(reviewer))
    assert answer.status_code == 409, answer.text
