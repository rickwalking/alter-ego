"""An administrator works as a company the personal deployment serves.

Gherkin: tests/features/dashboard_tenants_ae0685.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select

from rag_backend.api.routes.carousels.create_hook_photo import refuse_library_photo
from rag_backend.application.services.carousel.palette_resolver_service import (
    PaletteResolverService,
)
from rag_backend.domain.constants.carousel_cover_pick import ERR_COVER_PICK_NOT_POV
from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.notification import NotificationModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
    QualityRubricModel,
)
from rag_backend.modules.business_profile import (
    NotInCompanyError,
    publishable_carousels,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_PROFILE = "/api/business-profile"
_CHOICES = "/api/business-profile/choices"
_BODY = {"topic": "Quem recebe o seguro", "audience": "Adultos", "niche": "Seguros"}
_COMPANY_BODY = {**_BODY, "content_mode": "educational"}
_START = {"topic": "t", "audience": "a", "brief": "b", "sources": []}
_COOKIE = "studio_company"
_REFUSED = "company_choice_not_allowed"
_NOT_SERVED = "company_not_served_here"
_NOT_HERE = "not_available_in_company"


@pytest.fixture
def companies(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The personal deployment, which also serves the test company."""
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
async def admin(client: AsyncClient) -> AsyncClient:
    """The client, signed in as an administrator."""
    user = await create_test_user("admin@integration.test", UserRole.ADMIN)
    client.headers.update(auth_headers_for(user))
    return client


def _choose(client: AsyncClient, key: str | None) -> None:
    client.cookies.clear()
    if key is not None:
        client.cookies.set(_COOKIE, key)


def _not_pov(response: Response) -> None:
    """A company has no format with a cover, so there is no cover to choose."""
    assert response.status_code == 422, response.text
    assert response.json()["detail"] == ERR_COVER_PICK_NOT_POV


def _refused(response: Response, code: str) -> None:
    assert response.status_code == 403, response.text
    assert response.json()["code"] == code


async def _create(
    client: AsyncClient, key: str | None, **fields: object
) -> dict[str, object]:
    _choose(client, key)
    body = {**(_BODY if key is None else _COMPANY_BODY), **fields}
    response = await client.post(_URL, json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def _row(project_id: object) -> CarouselProjectModel:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, str(project_id))
    assert row is not None
    return row


async def _add(*rows: object) -> None:
    async with get_session_maker()() as session:
        session.add_all(rows)
        await session.commit()


async def _names(
    model: type[PersonaProfileModel] | type[QualityRubricModel],
) -> dict[str, str]:
    async with get_session_maker()() as session:
        rows = await session.scalars(select(model))
        return {str(row.name): str(row.id) for row in rows}


async def _listed(client: AsyncClient, key: str | None) -> set[str]:
    _choose(client, key)
    response = await client.get(_URL)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == len(body["items"])
    return {str(item["id"]) for item in body["items"]}


# Scenario: No companies listed
async def test_without_a_list_only_the_own_studio_is_there(
    admin: AsyncClient,
) -> None:
    _choose(admin, TEST_COMPANY)
    _refused(await admin.get(_PROFILE), _NOT_SERVED)
    _choose(admin, "pedro")
    assert (await admin.get(_PROFILE)).json()["key"] == "pedro"
    assert [one["key"] for one in (await admin.get(_CHOICES)).json()] == ["pedro"]
    assert (await admin.get("/api/personas")).status_code == 200
    created = await admin.post(_URL, json=_BODY)
    assert created.json()["business_profile_key"] == "pedro"


# Scenario: Choosing a company
async def test_a_new_carousel_belongs_to_the_chosen_company(
    admin: AsyncClient, companies: None
) -> None:
    personal = await _create(admin, None)
    company = await _create(admin, TEST_COMPANY)
    row = await _row(company["id"])

    assert row.business_profile_key == TEST_COMPANY
    assert row.business_profile_snapshot is not None
    assert row.business_profile_snapshot["profile"]["key"] == TEST_COMPANY
    assert row.persona_id == (await _names(PersonaProfileModel))["Seguros (teste)"]
    rubrics = await _names(QualityRubricModel)
    assert row.rubric_id == rubrics["Seguros (teste): qualidade do carrossel"]
    assert await _listed(admin, None) == {str(personal["id"])}
    assert await _listed(admin, "pedro") == {str(personal["id"])}
    assert await _listed(admin, TEST_COMPANY) == {str(company["id"])}


# Scenario: Choosing a company
async def test_the_board_and_the_calendar_follow_the_choice(
    admin: AsyncClient, companies: None
) -> None:
    ids = {key: str((await _create(admin, key))["id"]) for key in (None, TEST_COMPANY)}
    async with get_session_maker()() as session:
        for project_id in ids.values():
            row = await session.get(CarouselProjectModel, project_id)
            assert row is not None
            row.phase_status = "awaiting_human"
        await session.commit()
    for chosen, other in ((None, TEST_COMPANY), (TEST_COMPANY, None)):
        _choose(admin, chosen)
        board = await admin.get("/api/workflow-board")
        assert ids[chosen] in board.text
        assert ids[other] not in board.text
    _choose(admin, None)
    calendar = await admin.get("/api/content-calendar")
    assert ids[None] in calendar.text
    assert ids[TEST_COMPANY] not in calendar.text


# Scenario: Choosing a company
async def test_the_studio_reads_the_chosen_profile(
    admin: AsyncClient, companies: None
) -> None:
    _choose(admin, TEST_COMPANY)
    profile = (await admin.get(_PROFILE)).json()
    assert profile["key"] == TEST_COMPANY
    assert not profile["publication_enabled"]
    choices = (await admin.get(_CHOICES)).json()
    assert [one["key"] for one in choices] == ["pedro", TEST_COMPANY]
    _choose(admin, "pedro")
    assert (await admin.get(_PROFILE)).json()["publication_enabled"]


# Scenario: A forged choice
async def test_a_user_who_is_not_an_administrator_is_refused(
    client: AsyncClient, companies: None
) -> None:
    _choose(client, TEST_COMPANY)
    _refused(await client.post(_URL, json=_COMPANY_BODY), _REFUSED)
    for path in (_URL, _PROFILE, "/api/personas"):
        _refused(await client.get(path), _REFUSED)
    assert (await client.get(_CHOICES)).status_code == 403
    _choose(client, None)
    assert await _listed(client, None) == set()


# Scenario: A choice that is not served
@pytest.mark.parametrize("key", ["seguros-de-vida", "nobody", "../pedro"])
async def test_a_company_that_is_not_served_is_refused(
    admin: AsyncClient, companies: None, key: str
) -> None:
    _choose(admin, key)
    _refused(await admin.get(_URL), _NOT_SERVED)
    _refused(await admin.get("/api/personas"), _NOT_SERVED)
    assert (await admin.get(_CHOICES)).status_code == 200


# Scenario: A stale choice after the session ended
async def test_a_signed_out_visitor_gets_the_usual_answers(
    client: AsyncClient, companies: None
) -> None:
    client.headers.pop("Authorization")
    _choose(client, TEST_COMPANY)
    login = {"email": "nobody@example.com", "password": "wrong-password"}
    assert (await client.post("/api/auth/token", json=login)).status_code == 401
    assert (await client.get("/api/public/blog-posts")).status_code == 200
    assert (await client.get(_PROFILE)).status_code == 401
    client.headers["Authorization"] = "Bearer not-a-token"
    assert (await client.get(_PROFILE)).status_code == 401


# Scenario: The owner's data in a company
@pytest.mark.parametrize(
    "path",
    [
        "/api/carousels/creator-assets",
        "/api/content-calendar",
        "/api/documents",
        "/api/editorial-analytics",
        "/api/generation-runs",
        "/api/knowledge/carousel-sources",
        "/api/palettes",
        "/api/personas",
        "/api/rubrics",
    ],
)
async def test_the_owners_material_is_refused_in_a_company(
    admin: AsyncClient, companies: None, path: str
) -> None:
    _choose(admin, TEST_COMPANY)
    _refused(await admin.get(path), _NOT_HERE)


# Scenario: The company's persona and rubric stay out of the owner's
async def test_the_owner_neither_sees_nor_uses_the_companys_rows(
    admin: AsyncClient, companies: None
) -> None:
    await _create(admin, TEST_COMPANY)
    personas = await _names(PersonaProfileModel)
    rubrics = await _names(QualityRubricModel)
    persona = personas["Seguros (teste)"]
    rubric = rubrics["Seguros (teste): qualidade do carrossel"]
    _choose(admin, None)

    assert persona not in (await admin.get("/api/personas")).text
    assert rubric not in (await admin.get("/api/rubrics")).text
    for url in (f"/api/personas/{persona}", f"/api/rubrics/{rubric}"):
        assert (await admin.get(url)).status_code == 404
        assert (await admin.put(url, json={"name": "X"})).status_code == 404
        assert (await admin.delete(url)).status_code == 404
    for field, value in (("persona_id", persona), ("rubric_id", rubric)):
        response = await admin.post(_URL, json={**_BODY, field: value})
        assert response.status_code == 404, response.text
    created = await _row((await _create(admin, None))["id"])
    assert created.rubric_id is None
    start = await admin.post(
        f"{_URL}/{created.id}/workflow/start", json={**_START, "persona_id": persona}
    )
    assert start.status_code == 404, start.text


# Scenario: The owner's persona stays out of the company
async def test_the_company_neither_gets_nor_uses_the_owners_rows(
    admin: AsyncClient, companies: None
) -> None:
    persona = PersonaProfileModel(name="Pedro Marins", description="d")
    rubric = QualityRubricModel(
        name="Do dono",
        description="d",
        applicable_content_types=["carousel"],
        is_default=True,
    )
    await _add(persona, rubric)
    owners = {
        "persona_id": (await _names(PersonaProfileModel))["Pedro Marins"],
        "rubric_id": (await _names(QualityRubricModel))["Do dono"],
    }
    _choose(admin, TEST_COMPANY)
    for field, value in owners.items():
        response = await admin.post(_URL, json={**_COMPANY_BODY, field: value})
        assert response.status_code == 404, response.text
    created = await _row((await _create(admin, TEST_COMPANY))["id"])
    assert created.persona_id != owners["persona_id"]
    assert created.rubric_id != owners["rubric_id"]
    personal = await _row((await _create(admin, None))["id"])
    assert personal.rubric_id == owners["rubric_id"]


# Scenario: A carousel of another company
async def test_a_company_carousel_opens_without_the_choice(
    admin: AsyncClient, companies: None
) -> None:
    created = await _create(admin, TEST_COMPANY)
    _choose(admin, None)
    opened = await admin.get(f"{_URL}/{created['id']}")
    assert opened.json()["business_profile_key"] == TEST_COMPANY
    photo = await admin.put(
        f"{_URL}/{created['id']}/cover",
        json={"asset_id": str(created["id"]), "expected_version": 1},
    )
    _not_pov(photo)
    blog = {"project_id": str(created["id"]), "language": "pt"}
    _refused(await admin.post("/api/blog-posts/from-carousel", json=blog), _NOT_HERE)


# Scenario: The owner's data in a company
async def test_a_company_carousel_uses_no_library_photo_or_palette(
    admin: AsyncClient, companies: None
) -> None:
    created = await _create(admin, None)
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, str(created["id"]))
        assert row is not None
        project = row.to_entity()
        project.theme = str(uuid4())
        palettes = AsyncMock()
        await PaletteResolverService(palettes).resolve(project)
        palettes.get_by_id.assert_awaited_once()
        refuse_library_photo(project)
        project.business_profile_key = TEST_COMPANY
        project.hook_asset_id = uuid4()
        with pytest.raises(NotInCompanyError):
            refuse_library_photo(project)
        await PaletteResolverService(palettes).resolve(project)
        palettes.get_by_id.assert_awaited_once()
        palettes.list_active.assert_not_awaited()
    company = await _create(admin, TEST_COMPANY)
    for choice in (None, TEST_COMPANY):
        _choose(admin, choice)
        body = {"creator_asset_id": str(uuid4())}
        hook = f"{_URL}/{company['id']}/hook-photo"
        _refused(await admin.put(hook, json=body), _NOT_HERE)
        _not_pov(await admin.get(f"{_URL}/{company['id']}/cover-options"))
        generations = f"{_URL}/{company['id']}/cover-generations"
        _refused(await admin.get(generations), _NOT_HERE)


# Scenario: The owner's chat and a company's carousel
async def test_the_chat_takes_no_carousel_of_a_company(
    admin: AsyncClient, companies: None
) -> None:
    ids = {key: (await _create(admin, key))["id"] for key in (None, TEST_COMPANY)}
    for key in (None, TEST_COMPANY):
        _choose(admin, key)
        body = {"title": "t", "metadata": {"project_id": ids[TEST_COMPANY]}}
        _refused(await admin.post("/api/conversations", json=body), _NOT_HERE)
    _choose(admin, None)
    body = {"title": "t", "metadata": {"project_id": ids[None]}}
    assert (await admin.post("/api/conversations", json=body)).status_code == 201


# Scenario: Publishing for a listed company
async def test_public_lists_compare_the_company_not_only_the_permission(
    admin: AsyncClient, companies: None
) -> None:
    ids = {key: str((await _create(admin, key))["id"]) for key in (None, TEST_COMPANY)}
    async with get_session_maker()() as session:
        for project_id in ids.values():
            row = await session.get(CarouselProjectModel, project_id)
            assert row is not None
            row.status, row.is_public = "completed", True
            stored = deepcopy(dict(row.business_profile_snapshot or {}))
            stored["profile"]["publication"]["enabled"] = True
            row.business_profile_snapshot = stored
        await session.commit()
        shown = await session.scalars(
            select(CarouselProjectModel.id).where(publishable_carousels())
        )
        assert set(shown) == {ids[None]}


# Scenario: Publishing for a listed company
async def test_a_company_carousel_is_never_public(
    admin: AsyncClient, companies: None
) -> None:
    created = await _create(admin, TEST_COMPANY)
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, str(created["id"]))
        assert row is not None
        row.status, row.workflow_status = "completed", "approved_for_publish"
        row.is_public = True
        await session.commit()
    for key in (None, TEST_COMPANY):
        _choose(admin, key)
        for path in ("publish", "publish/instagram"):
            response = await admin.post(f"{_URL}/{created['id']}/{path}", json={})
            assert response.status_code == 409, response.text
            assert response.json()["code"] == "profile_publication_not_allowed"
    admin.headers.pop("Authorization")
    public = await admin.get(f"{_URL}/{created['id']}/public")
    assert public.status_code in {401, 403, 404, 409}
    assert str(created["id"]) not in (await admin.get(_URL)).text


# Scenario: Choosing a company
async def test_the_queue_and_the_notices_are_the_owners(
    admin: AsyncClient, companies: None
) -> None:
    ids = {key: str((await _create(admin, key))["id"]) for key in (None, TEST_COMPANY)}
    owner = str((await _row(ids[None])).owner_id)
    await _add(
        *(
            GenerationRunModel(
                id=uuid4(),
                kind="workflow_resume",
                dedupe_key=f"k:{project_id}",
                status="queued",
                payload={"project_title": "t"},
                phase_attempts={},
                attempts=0,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
                carousel_project_id=project_id,
            )
            for project_id in ids.values()
        ),
        *(
            NotificationModel(
                user_id=owner,
                notification_type="review_request",
                title="t",
                body="b",
                content_type="carousel",
                content_id=project_id,
            )
            for project_id in ids.values()
        ),
        *(
            NotificationModel(
                user_id=owner,
                notification_type="other",
                title=title,
                content_type=kind,
            )
            for title, kind in (("of a post", "blog_post"), ("of nothing", None))
        ),
    )
    _choose(admin, None)
    queue = await admin.get("/api/generation-runs")
    assert queue.status_code == 200, queue.text
    assert ids[None] in queue.text
    assert ids[TEST_COMPANY] not in queue.text
    for chosen, other in ((None, TEST_COMPANY), (TEST_COMPANY, None)):
        _choose(admin, chosen)
        notices = await admin.get("/api/notifications")
        assert notices.status_code == 200, notices.text
        assert ids[chosen] in notices.text
        assert ids[other] not in notices.text
        for title in ("of a post", "of nothing"):
            assert (title in notices.text) == (chosen is None)
