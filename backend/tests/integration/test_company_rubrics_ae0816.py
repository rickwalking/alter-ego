"""The rubrics of a company over HTTP, beside another company and the personal studio.

Gherkin: tests/features/company_rubrics_ae0816.feature
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.domain.models import UserRole
from rag_backend.domain.models.carousel_rubric import CarouselRubric
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CompanyRubricModel,
    QualityRubricModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import COOKIE_CHOSEN_COMPANY
from rag_backend.modules.editorial.public import CarouselRubricAcl
from rag_backend.modules.studio_companies.constants import MOST_RUBRICS
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import Json, companies
from tests.support.studio_company import studio_company

__all__ = ["companies"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("companies")]

_OURS, _OWNERS, _CAROUSELS = (
    "/api/business-profile/rubrics",
    "/api/rubrics",
    "/api/carousels",
)
_UNKNOWN = (404, "rubric_not_found")
_CAROUSEL = {
    "topic": "Quem recebe",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}


def _criterion(name: str = "Clareza", **values: object) -> Json:
    return {
        "name": name,
        "description": "Uma ideia por slide",
        "weight": 1.0,
        "min_threshold": 0.7,
        "prompt_template": "",
        **values,
    }


def _rubric(name: str = "Nossa", **values: object) -> Json:
    return {"name": name, "criteria": [_criterion()], **values}


def _owners_rubric(name: str, **values: object) -> Json:
    full = _criterion(id="c", evaluation_method="ai_auto", scoring_scale="0-100")
    return {"name": name, "criteria": [full], **values}


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(limiter, "enabled", False)


async def _member(company: str = TEST_COMPANY) -> dict[str, str]:
    return signed_in(await company_user(company))


async def _add(client: AsyncClient, headers: dict[str, str], body: Json) -> Json:
    made = await client.post(_OURS, json=body, headers=headers)
    assert made.status_code == 201, made.text
    return dict(made.json())


async def _listed(client: AsyncClient, headers: dict[str, str]) -> list[Json]:
    answer = await client.get(_OURS, headers=headers)
    assert answer.status_code == 200, answer.text
    assert answer.json()["total"] == len(answer.json()["items"])
    return list(answer.json()["items"])


async def _create(
    client: AsyncClient, headers: dict[str, str], **body: object
) -> Response:
    return await client.post(_CAROUSELS, json={**_CAROUSEL, **body}, headers=headers)


async def _scored_by(carousel: Response) -> CarouselRubric:
    assert carousel.status_code == 201, carousel.text
    async with get_session_maker()() as session:
        found = await CarouselRubricAcl(session).project_rubric(carousel.json()["id"])
    assert found is not None
    return found


def _said(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["detail"]


async def _refused_everywhere(
    client: AsyncClient, headers: dict[str, str], rubric_id: str
) -> None:
    """Changing, removing and using it each answer like an id nobody has."""
    place = f"{_OURS}/{rubric_id}"
    assert _said(await client.put(place, json=_rubric(), headers=headers)) == _UNKNOWN
    assert _said(await client.delete(place, headers=headers)) == _UNKNOWN
    used = await _create(client, headers, rubric_id=rubric_id)
    assert _said(used) == _UNKNOWN


# Scenario: A rubric is made, read, changed and removed
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_made_changed_and_removed(client: AsyncClient, company: str) -> None:
    headers = await _member(company)
    (studio,) = await _listed(client, headers)
    assert studio["is_default"] is True and studio["criteria"]

    made = await _add(client, headers, _rubric(is_default=True))
    assert (made["is_default"], made["version"]) == (False, 1)
    assert made["applicable_content_types"] == ["carousel"]
    (criterion,) = made["criteria"]
    assert (criterion["evaluation_method"], criterion["scoring_scale"]) == (
        "ai_auto",
        "0-100",
    )
    place = f"{_OURS}/{made['id']}"
    changed = await client.put(place, json=_rubric("Outra"), headers=headers)
    assert changed.status_code == 200, changed.text
    assert (changed.json()["id"], changed.json()["version"]) == (made["id"], 2)
    assert [each["name"] for each in await _listed(client, headers)][1:] == ["Outra"]

    assert (await client.delete(place, headers=headers)).status_code == 204
    assert len(await _listed(client, headers)) == 1
    async with get_session_maker()() as session:
        assert await session.get(QualityRubricModel, made["id"]) is None
        assert list(await session.scalars(select(CompanyRubricModel))) == []


# Scenario: A rubric is made, read, changed and removed
async def test_a_company_that_was_invited(client: AsyncClient) -> None:
    company = await studio_company(client)
    (before,) = await _listed(client, company.headers)
    await _add(client, company.headers, _rubric())
    usual = await _scored_by(await _create(client, company.headers))
    first, own = await _listed(client, company.headers)
    assert (first["id"], first["is_default"]) == (usual.id, True)
    assert first["criteria"] == before["criteria"]
    assert own["name"] == "Nossa"


# Scenario: The administrator works in the company
# Scenario: The personal studio and the rubric of a company
async def test_the_administrator_and_the_personal_studio(client: AsyncClient) -> None:
    admin = await admin_headers()
    there = {**admin, "Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
    made = await _add(client, there, _rubric())
    names = [each["name"] for each in await _listed(client, await _member())]
    assert names[1:] == ["Nossa"]
    assert len(await _listed(client, await _member(NEW_COMPANY))) == 1

    refused = (409, "only_a_company_has_these_rubrics")
    assert _said(await client.get(_OURS, headers=admin)) == refused
    added = await client.post(_OURS, json=_rubric(), headers=admin)
    assert _said(added) == refused

    listed = await client.get(_OWNERS, headers=admin)
    assert made["id"] not in {each["id"] for each in listed.json()["items"]}
    place, body = f"{_OWNERS}/{made['id']}", _owners_rubric("Minha")
    tried = {"content_type": "carousel", "content_text": "texto"}
    for answer in (
        await client.get(place, headers=admin),
        await client.put(place, json=body, headers=admin),
        await client.delete(place, headers=admin),
        await client.post(f"{place}/evaluate", json=tried, headers=admin),
    ):
        assert answer.status_code == 404, answer.text
    used = await _create(client, admin, rubric_id=made["id"])
    assert _said(used) == _UNKNOWN


# Scenario: The rubric of another company
# Scenario: The rubric of the owner
# Scenario: The rubric of the studio stays as it is
async def test_the_rubrics_of_others(client: AsyncClient) -> None:
    ours, invited = await _member(), (await studio_company(client)).headers
    theirs = (await studio_company(client)).headers
    others = await _add(client, theirs, _rubric())
    owners = await client.post(
        _OWNERS, json=_owners_rubric("Do dono"), headers=await admin_headers()
    )
    assert owners.status_code == 201, owners.text
    usual = await _scored_by(await _create(client, theirs))
    for rubric_id in (others["id"], owners.json()["id"], usual.id, str(uuid4())):
        await _refused_everywhere(client, ours, rubric_id)
        await _refused_everywhere(client, invited, rubric_id)
    studios = f"{_OURS}/{usual.id}"
    changed = await client.put(studios, json=_rubric(), headers=theirs)
    assert _said(changed) == _UNKNOWN
    assert _said(await client.delete(studios, headers=theirs)) == _UNKNOWN
    assert len(await _listed(client, theirs)) == 2


# Scenario: A name claims nothing
async def test_a_name_claims_nothing(client: AsyncClient) -> None:
    admin = await admin_headers()
    owners = await client.post(
        _OWNERS, json=_owners_rubric("Do dono", is_default=True), headers=admin
    )
    target = await studio_company(client)
    thief = await studio_company(client)
    (kit,) = await _listed(client, await _member(NEW_COMPANY))
    taken = ["Do dono", f"studio {target.key}", str(kit["name"])]
    for name in taken:
        await _add(client, thief.headers, _rubric(name))
    stolen = {each["id"] for each in (await _listed(client, thief.headers))[1:]}

    for headers, studios in (
        (target.headers, f"studio {target.key}"),
        (await _member(NEW_COMPANY), kit["name"]),
        (admin, "Do dono"),
        (thief.headers, f"studio {thief.key}"),
    ):
        got = await _scored_by(await _create(client, headers))
        assert got.name == studios
        assert got.id not in stolen
    for headers in (target.headers, await _member(NEW_COMPANY)):
        assert len(await _listed(client, headers)) == 1
    seen = (await client.get(_OWNERS, headers=admin)).json()["items"]
    assert [each["id"] for each in seen] == [owners.json()["id"]]


# Scenario: The owner cannot take the name a company starts with
async def test_the_owner_cannot_take_a_companys_name(client: AsyncClient) -> None:
    admin = await admin_headers()
    (kit,) = await _listed(client, await _member())
    mine = await client.post(_OWNERS, json=_owners_rubric("Minha"), headers=admin)
    place = f"{_OWNERS}/{mine.json()['id']}"
    for name in (str(kit["name"]).upper(), "studio c-abcdefghijkl", " Studio C-x "):
        for answer in (
            await client.post(_OWNERS, json=_owners_rubric(name), headers=admin),
            await client.put(place, json={"name": name}, headers=admin),
        ):
            assert answer.status_code == 422, answer.text
            assert answer.json()["code"] == "rubric_name_taken"
    kept = await client.get(place, headers=admin)
    assert (kept.json()["name"], kept.json()["version"]) == ("Minha", 1)


# Scenario: The choice of a new carousel
async def test_the_choice_of_a_new_carousel(client: AsyncClient) -> None:
    headers = await _member()
    made = await _add(client, headers, _rubric())
    chosen = await _scored_by(await _create(client, headers, rubric_id=made["id"]))
    assert (chosen.id, chosen.name) == (made["id"], "Nossa")
    usual = await _scored_by(await _create(client, headers))
    (studio, _own) = await _listed(client, headers)
    assert usual.id == studio["id"]
    named = await _scored_by(await _create(client, headers, rubric_id=studio["id"]))
    assert named.id == usual.id


# Scenario: A rubric is changed while carousels use it
async def test_a_change_while_carousels_use_it(client: AsyncClient) -> None:
    headers = await _member()
    made = await _add(client, headers, _rubric())
    later = await _add(client, headers, _rubric("Depois"))
    old = await _create(client, headers, rubric_id=made["id"])
    before = await _scored_by(old)
    async with get_session_maker()() as session:
        row = await session.get(QualityRubricModel, made["id"])
        assert row is not None
        row.created_at = datetime(2027, 1, 1, tzinfo=UTC)
        await session.commit()

    body = _rubric("Nossa 2", criteria=[_criterion("Tom"), _criterion("Fonte")])
    place = f"{_OURS}/{made['id']}"
    changed = (await client.put(place, json=body, headers=headers)).json()
    assert changed["id"] != made["id"]
    assert changed["version"] == 2
    assert [each["id"] for each in changed["criteria"]] == ["c1", "c2"]
    assert await _scored_by(old) == before
    listed = [each["id"] for each in (await _listed(client, headers))[1:]]
    assert listed == [changed["id"], later["id"]]

    await _refused_everywhere(client, headers, made["id"])
    new = await _scored_by(await _create(client, headers, rubric_id=changed["id"]))
    assert [each["name"] for each in new.criteria] == ["Tom", "Fonte"]


# Scenario: A rubric is removed while carousels use it
async def test_a_removal_while_carousels_use_it(client: AsyncClient) -> None:
    headers = await _member()
    made = await _add(client, headers, _rubric())
    old = await _create(client, headers, rubric_id=made["id"])
    before = await _scored_by(old)
    gone = await client.delete(f"{_OURS}/{made['id']}", headers=headers)
    assert gone.status_code == 204
    assert await _scored_by(old) == before
    assert len(await _listed(client, headers)) == 1
    await _refused_everywhere(client, headers, made["id"])
    async with get_session_maker()() as session:
        rows = list(await session.scalars(select(CarouselProjectModel.rubric_id)))
    assert rows == [made["id"]]


# Scenario: Limits
@pytest.mark.parametrize(
    "body",
    [
        {"criteria": []},
        {"criteria": [_criterion()] * 13},
        {"name": "  "},
        {"name": "n" * 256},
        {"description": "d" * 1001},
        {"criteria": [_criterion(" ")]},
        {"criteria": [_criterion("n" * 201)]},
        {"criteria": [_criterion(description="d" * 1001)]},
        {"criteria": [_criterion(prompt_template="p" * 1001)]},
        {"criteria": [_criterion(weight=1.1)]},
        {"criteria": [_criterion(min_threshold=-0.1)]},
    ],
)
async def test_what_is_too_much_is_refused(client: AsyncClient, body: Json) -> None:
    headers = await _member()
    refused = await client.post(_OURS, json={**_rubric(), **body}, headers=headers)
    assert refused.status_code == 422, refused.text
    assert len(await _listed(client, headers)) == 1


# Scenario: Limits
async def test_a_company_has_so_many_rubrics(client: AsyncClient) -> None:
    headers = await _member()
    made = [await _add(client, headers, _rubric(f"{n}")) for n in range(MOST_RUBRICS)]
    one_more = await client.post(_OURS, json=_rubric(), headers=headers)
    assert _said(one_more) == (409, "company_rubric_limit_reached")
    place = f"{_OURS}/{made[0]['id']}"
    assert (await client.put(place, json=_rubric(), headers=headers)).status_code == 200
    assert (await client.delete(place, headers=headers)).status_code == 204
    await _add(client, headers, _rubric())
    await _add(client, await _member(NEW_COMPANY), _rubric())


# Scenario: Who may change the rubrics
async def test_nobody_without_a_session(client: AsyncClient) -> None:
    del client.headers["Authorization"]
    assert (await client.get(_OURS)).status_code == 401


# Scenario: Who may change the rubrics
async def test_an_editor_of_the_owner_has_no_company(client: AsyncClient) -> None:
    editor = await create_test_user(f"{uuid4().hex}@x.test", UserRole.EDITOR)
    cookie = {"Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
    headers = {**auth_headers_for(editor), **cookie}
    assert (await client.get(_OURS, headers=headers)).status_code == 403
