"""The saved covers over HTTP: the library, creating a carousel, the publish step.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    EditorialCoverResults,
)
from rag_backend.modules.editorial.infrastructure.cover_generations import (
    SqlCoverGenerationRepository,
)
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.cover_generation_support import (
    THESIS,
    cover_png,
    install_renders,
    project,
    set_project,
)
from tests.integration.hook_photo_support import hook_photo_id
from tests.integration.saved_cover_support import (
    CoverSeed,
    asset_row,
    carousel,
    generations,
    put_on_slide_one,
    save_cover,
)
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_URL = "/api/carousels/saved-covers"
_NOT_FOUND = "saved_cover_not_found"
_NOT_ALLOWED = "cover_pick_asset_not_allowed"


@pytest.fixture(autouse=True)
def _fresh_limiter() -> Iterator[None]:
    from rag_backend.api.middleware.rate_limiting import limiter

    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def renders(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return install_renders(monkeypatch)


@pytest.fixture
async def owner(client: AsyncClient, asset_dirs: Path) -> str:
    """The id of an administrator the client is signed in as."""
    del asset_dirs
    user = await create_test_user("owner@integration.test", UserRole.ADMIN)
    client.headers.update(auth_headers_for(user))
    return str(user.id)


@pytest.fixture
def company(monkeypatch: pytest.MonkeyPatch, asset_dirs: Path) -> Iterator[str]:
    """The personal deployment, which also serves the test company."""
    del asset_dirs
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield TEST_COMPANY
    get_settings.cache_clear()


def _work_as(client: AsyncClient, key: str | None) -> None:
    client.cookies.clear()
    if key is not None:
        client.cookies.set("studio_company", key)


async def _listed(client: AsyncClient) -> list[tuple[str, int]]:
    response = await client.get(_URL)
    assert response.status_code == 200, response.text
    return [(item["asset_id"], item["uses"]) for item in response.json()["items"]]


async def _mark(client: AsyncClient, asset_id: str, *, hidden: bool) -> Response:
    return await client.patch(f"{_URL}/{asset_id}", json={"hidden": hidden})


async def _create(client: AsyncClient, cover_id: str, **fields: object) -> Response:
    body = {
        "topic": "T",
        "audience": "Devs",
        "niche": "IA",
        "content_mode": "pov",
        "pov_thesis": THESIS,
        "saved_cover_id": cover_id,
        **fields,
    }
    return await client.post("/api/carousels", json=body)


async def _pick(client: AsyncClient, project_id: str, asset_id: str) -> Response:
    return await client.put(
        f"/api/carousels/{project_id}/cover",
        json={"asset_id": asset_id, "expected_version": 4},
    )


async def _options(client: AsyncClient, project_id: str) -> list[tuple[str, str]]:
    response = await client.get(f"/api/carousels/{project_id}/cover-options")
    assert response.status_code == 200, response.text
    return [(one["asset_id"], one["source"]) for one in response.json()["options"]]


# Scenario: Every generated cover is in the library, least used first
async def test_the_least_used_cover_comes_first(
    client: AsyncClient, owner: str
) -> None:
    often = await save_cover(CoverSeed(owner_id=owner, color=1))
    older = await save_cover(CoverSeed(owner_id=owner, color=2))
    newer = await save_cover(CoverSeed(owner_id=owner, color=3))
    for _ in range(2):
        await put_on_slide_one(often)

    assert await _listed(client) == [(newer, 0), (older, 0), (often, 2)]


# Scenario: Only generated images are offered
async def test_only_generated_images_are_offered(
    client: AsyncClient, owner: str, renders: list[str]
) -> None:
    sent = await save_cover(CoverSeed(owner_id=owner, color=1, generated=False))
    photo = await hook_photo_id(client)

    assert await _listed(client) == []
    for asset_id in (sent, photo):
        assert (await _create(client, asset_id, hook_asset_id=photo)).status_code == 422
        assert (await client.get(f"{_URL}/{asset_id}/image")).status_code == 404
        assert (await _mark(client, asset_id, hidden=True)).status_code == 404


# Scenario: A cover that was only used by failed carousels counts as unused
async def test_a_failed_carousel_is_no_use(client: AsyncClient, owner: str) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    await put_on_slide_one(cover, status="failed")

    assert await _listed(client) == [(cover, 0)]


# Scenario: A hidden cover is not offered again
# Scenario: A hidden cover can be shown again
async def test_hide_and_show_a_cover(
    client: AsyncClient, owner: str, renders: list[str]
) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    user = await put_on_slide_one(cover)
    photo = await hook_photo_id(client)
    finished = await project(client, photo)

    assert (await _mark(client, cover, hidden=True)).status_code == 204

    assert await _listed(client) == []
    assert await _options(client, finished) == [(photo, "library")]
    refused = await _pick(client, finished, cover)
    assert (refused.status_code, refused.json()["detail"]) == (422, _NOT_ALLOWED)
    assert (await _create(client, cover, hook_asset_id=photo)).status_code == 422
    assert (await client.get(f"{_URL}/{cover}/image")).status_code == 200
    kept = (await carousel(user)).slide_cover
    assert kept is not None
    assert kept["asset_id"] == cover

    assert (await _mark(client, cover, hidden=False)).status_code == 204
    assert await _listed(client) == [(cover, 1)]


# Scenario: A hidden cover is not offered again
async def test_a_hidden_cover_leaves_its_own_carousel_choices(
    client: AsyncClient, owner: str, renders: list[str]
) -> None:
    photo = await hook_photo_id(client)
    finished = await project(client, photo)
    own = await save_cover(CoverSeed(owner_id=owner, color=1, project_id=finished))
    assert await _options(client, finished) == [(photo, "library"), (own, "generated")]

    await _mark(client, own, hidden=True)

    assert await _options(client, finished) == [(photo, "library")]


# Scenario: A cover whose file is gone is not offered
async def test_a_cover_without_its_file_is_not_offered(
    client: AsyncClient, owner: str, asset_dirs: Path
) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    for stored in (asset_dirs / "assets").glob("*.webp"):
        stored.unlink()

    assert await _listed(client) == []
    assert (await client.get(f"{_URL}/{cover}/image")).status_code == 404
    assert (await _create(client, cover, hook_asset_id=str(uuid4()))).status_code == 400


# Scenario: Create a carousel with a saved cover
async def test_create_a_carousel_with_a_saved_cover(
    client: AsyncClient, owner: str, asset_dirs: Path
) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    photo = await hook_photo_id(client)
    before = await generations()

    created = await _create(client, cover, hook_asset_id=photo)

    assert created.status_code == 201, created.text
    row = await carousel(created.json()["id"])
    stored = await asset_row(cover)
    assert row.slide_cover == {
        "asset_id": cover,
        "kind": "ai_image",
        "staged_path": stored.relative_path,
        "credit": "",
    }
    assert row.hook_asset_id == photo
    assert (asset_dirs / "output" / str(row.id) / str(stored.relative_path)).is_file()
    assert await generations() == before
    assert await _listed(client) == [(cover, 1)]


# Scenario: A saved cover needs a slide 1 with a photo
async def test_a_news_carousel_takes_no_saved_cover(
    client: AsyncClient, owner: str
) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))

    refused = await _create(
        client, cover, content_mode="news_analysis", pov_thesis=None
    )

    assert refused.status_code == 422
    assert "saved_cover_id" in refused.text


# Scenario: A cover that may not be used creates nothing
async def test_a_cover_of_someone_else_creates_nothing(
    client: AsyncClient, owner: str
) -> None:
    other = await create_test_user("other@integration.test", UserRole.EDITOR)
    theirs = await save_cover(CoverSeed(owner_id=str(other.id), color=1))
    photo = await hook_photo_id(client)

    for asset_id in (theirs, str(uuid4())):
        refused = await _create(client, asset_id, hook_asset_id=photo)
        assert (refused.status_code, refused.json()["detail"]) == (422, _NOT_FOUND)

    assert (await client.get("/api/carousels")).json()["total"] == 0
    assert await _listed(client) == []
    assert (await client.get(f"{_URL}/{theirs}/image")).status_code == 404


# Scenario: Choose a saved cover on the publish step
# Scenario: The carousel's own covers are not listed twice
async def test_pick_a_saved_cover_on_the_publish_step(
    client: AsyncClient, owner: str, renders: list[str]
) -> None:
    photo = await hook_photo_id(client)
    finished = await project(client, photo)
    own = await save_cover(CoverSeed(owner_id=owner, color=1, project_id=finished))
    saved = await save_cover(CoverSeed(owner_id=owner, color=2))
    before = await generations()

    assert await _options(client, finished) == [
        (photo, "library"),
        (own, "generated"),
        (saved, "saved"),
    ]
    picked = await _pick(client, finished, saved)

    assert picked.status_code == 200, picked.text
    assert picked.json()["current_asset_id"] == saved
    row = await carousel(finished)
    assert row.slide_cover is not None
    assert (row.slide_cover["asset_id"], row.lock_version) == (saved, 5)
    assert renders == [finished]
    assert await generations() == before


# Scenario: A company sees only its own covers
async def test_a_company_sees_only_its_own_covers(
    client: AsyncClient, owner: str, company: str
) -> None:
    personal = await save_cover(CoverSeed(owner_id=owner, color=1))
    theirs = await save_cover(CoverSeed(owner_id=owner, color=2, company=company))
    colleague = await create_test_user("colleague@integration.test", UserRole.EDITOR)
    shared = await save_cover(
        CoverSeed(owner_id=str(colleague.id), color=3, company=company)
    )

    assert await _listed(client) == [(personal, 0)]
    _work_as(client, company)
    assert await _listed(client) == [(shared, 0), (theirs, 0)]
    assert (await client.get(f"{_URL}/{theirs}/image")).status_code == 200
    for response in (
        await client.get(f"{_URL}/{personal}/image"),
        await _mark(client, personal, hidden=True),
    ):
        assert (response.status_code, response.json()["detail"]) == (404, _NOT_FOUND)
    assert (await _mark(client, theirs, hidden=True)).status_code == 204
    assert await _listed(client) == [(shared, 0)]
    _work_as(client, None)
    assert await _listed(client) == [(personal, 0)]


# Scenario: The personal studio never reaches a company's cover
async def test_the_personal_studio_never_reaches_a_company_cover(
    client: AsyncClient, owner: str, company: str, renders: list[str]
) -> None:
    theirs = await save_cover(CoverSeed(owner_id=owner, color=1, company=company))
    photo = await hook_photo_id(client)
    finished = await project(client, photo)
    base = f"/api/carousels/{finished}"

    assert (await client.get(f"{_URL}/{theirs}/image")).status_code == 404
    assert (await _mark(client, theirs, hidden=True)).status_code == 404
    image = await client.get(f"/api/carousels/creator-assets/{theirs}/image")
    assert image.status_code == 404
    assert (await _create(client, theirs, hook_asset_id=photo)).status_code == 422
    assert (await _create(client, photo, hook_asset_id=theirs)).status_code == 400
    assert (await _pick(client, finished, theirs)).status_code == 422
    bound = await client.put(f"{base}/hook-photo", json={"creator_asset_id": theirs})
    assert bound.status_code == 400, bound.text
    row = await carousel(finished)
    assert (row.slide_cover, row.hook_asset_id, row.creator_asset_id) == (
        None,
        photo,
        None,
    )


# Scenario: Another company
async def test_a_company_carousel_refuses_a_personal_cover(
    client: AsyncClient, owner: str, company: str, renders: list[str]
) -> None:
    personal = await save_cover(CoverSeed(owner_id=owner, color=1))
    theirs = await save_cover(CoverSeed(owner_id=owner, color=2, company=company))
    photo = await hook_photo_id(client)
    finished = await project(client, photo)
    await set_project(finished, business_profile_key=company, hook_asset_id=None)
    _work_as(client, company)

    assert await _options(client, finished) == [(theirs, "saved")]
    for asset_id in (personal, photo):
        refused = await _pick(client, finished, asset_id)
        assert (refused.status_code, refused.json()["detail"]) == (422, _NOT_ALLOWED)
    assert renders == []
    assert (await _pick(client, finished, theirs)).status_code == 200
    created = await _create(client, personal, hook_asset_id=photo)
    assert created.status_code in {400, 403, 422}


# Scenario: Another company
async def test_a_cover_stored_for_another_company_is_never_rendered(
    client: AsyncClient, owner: str, company: str, asset_dirs: Path
) -> None:
    from rag_backend.modules.editorial.infrastructure.carousel_cover import (
        stage_slide_cover,
    )

    theirs = await save_cover(CoverSeed(owner_id=owner, color=1, company=company))
    project_id = await put_on_slide_one(theirs)

    async with get_session_maker()() as session:
        entity = (await carousel(project_id)).to_entity()
        assert not await stage_slide_cover(session, entity)


# Scenario: A company without covers
async def test_a_company_without_covers(
    client: AsyncClient, owner: str, company: str
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    _work_as(client, company)

    assert await _listed(client) == []
    created = await client.post(
        "/api/carousels",
        json={
            "topic": "Seguro",
            "audience": "Adultos",
            "niche": "Seguros",
            "content_mode": "educational",
        },
    )
    assert created.status_code == 201, created.text


# Scenario: A generated cover belongs to the company of its carousel
@pytest.mark.parametrize("key", [None, "pedro", TEST_COMPANY])
async def test_a_generated_cover_gets_the_company_of_its_carousel(
    client: AsyncClient, owner: str, company: str, key: str | None
) -> None:
    placeholder = await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await put_on_slide_one(placeholder, business_profile_key=key)
    await save_cover(CoverSeed(owner_id=owner, color=1, project_id=project_id))
    async with get_session_maker()() as session:
        (generation,) = await SqlCoverGenerationRepository(session).for_project(
            project_id
        )
        stored = await EditorialCoverResults(session).store(generation, cover_png())

    assert (await asset_row(str(stored))).business_profile_key == (key or "pedro")


# Scenario: The personal studio never reaches a company's cover
async def test_uploading_the_bytes_of_a_company_cover_is_refused(
    client: AsyncClient, owner: str, company: str, asset_dirs: Path
) -> None:
    theirs = await save_cover(CoverSeed(owner_id=owner, color=1, company=company))
    stored = await asset_row(theirs)
    with pytest.raises(ValueError, match="creator_asset_forbidden"):
        await save_cover(CoverSeed(owner_id=owner, color=1))

    assert (await asset_row(theirs)).role == stored.role


# Scenario: A company sees only its own covers
async def test_a_visitor_has_no_library(client: AsyncClient, asset_dirs: Path) -> None:
    refused = await client.get(_URL, headers={"Authorization": ""})
    assert refused.status_code == 401
