"""The frozen business profile through the real app.

Gherkin: tests/features/business_profile_snapshot.feature,
tests/features/educational_mode.feature
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

_URL = "/api/carousels"
_BODY = {"topic": "Quem recebe o seguro", "audience": "Adultos", "niche": "Seguros"}
_INSURANCE = "seguros-de-vida"
_FOREIGN = "carousel_profile_not_served_here"
_START = {"topic": "t", "audience": "a", "brief": "b", "sources": []}
_RESUME = {"action": "approve", "expected_version": 1}


@pytest.fixture
def insurance(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Turn the app into the insurance deployment."""
    monkeypatch.setenv("BUSINESS_PROFILE_KEY", _INSURANCE)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _row(project_id: str) -> CarouselProjectModel:
    async with get_session_maker()() as session:
        model = await session.get(CarouselProjectModel, project_id)
    assert model is not None
    return model


async def _store_profile(project_id: str, key: str | None) -> None:
    async with get_session_maker()() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        model.business_profile_key = key
        model.business_profile_snapshot = None
        model.workflow_status = "approved_for_publish"
        model.status = "completed"
        await session.commit()


async def _count() -> int:
    async with get_session_maker()() as session:
        rows = await session.scalar(
            select(func.count()).select_from(CarouselProjectModel)
        )
    return int(rows or 0)


async def _create(client: AsyncClient) -> dict[str, object]:
    response = await client.post(_URL, json=_BODY)
    assert response.status_code == 201, response.text
    return dict(response.json())


@pytest.mark.integration
class TestCreate:
    # Scenario: A new carousel stores the deployment's profile
    async def test_the_personal_request_is_unchanged_and_stamped(
        self, client: AsyncClient
    ) -> None:
        created = await _create(client)
        row = await _row(str(created["id"]))

        assert created["business_profile_key"] == "pedro"
        assert "business_profile_snapshot" not in created
        assert row.business_profile_key == "pedro"
        assert row.business_profile_snapshot is not None
        assert row.business_profile_snapshot["profile"]["key"] == "pedro"

    # Scenario: Mode not offered by the profile
    async def test_a_pov_carousel_is_refused_on_the_insurance_deployment(
        self, client: AsyncClient, insurance: None
    ) -> None:
        body = {**_BODY, "content_mode": "pov", "pov_thesis": "Tese"}
        photo = await _uploaded_photo(client)
        response = await client.post(_URL, json={**body, "hook_asset_id": photo})

        assert response.status_code == 422, response.text
        assert response.json()["code"] == "content_mode_not_offered_by_profile"
        assert await _count() == 0

    # Scenario: Only the insurance profile offers the mode
    async def test_the_insurance_deployment_stores_an_educational_carousel(
        self, client: AsyncClient, insurance: None
    ) -> None:
        body = {**_BODY, "content_mode": "educational"}
        response = await client.post(_URL, json=body)
        assert response.status_code == 201, response.text
        row = await _row(str(response.json()["id"]))
        assert row.presentation_policy_version == "educational_v1"
        assert row.slide_count == 8

        for refused in ({"slide_count": 9}, {"pov_thesis": "Tese"}):
            response = await client.post(_URL, json={**body, **refused})
            assert response.status_code == 422

    # Scenario: Only the insurance profile offers the mode
    async def test_the_personal_deployment_refuses_an_educational_carousel(
        self, client: AsyncClient
    ) -> None:
        response = await client.post(
            _URL, json={**_BODY, "content_mode": "educational"}
        )
        assert response.status_code == 422, response.text
        assert response.json()["code"] == "content_mode_not_offered_by_profile"
        assert await _count() == 0

    # Scenario: The client cannot choose the profile
    @pytest.mark.parametrize(
        "field", ["business_profile_key", "business_profile_snapshot"]
    )
    async def test_a_request_that_names_a_profile_is_refused(
        self, client: AsyncClient, field: str
    ) -> None:
        response = await client.post(_URL, json={**_BODY, field: "pedro"})
        assert response.status_code == 422
        assert await _count() == 0


async def _uploaded_photo(client: AsyncClient) -> str:
    from tests.integration.hook_photo_support import hook_photo_id

    return await hook_photo_id(client)


@pytest.mark.integration
class TestStoredCarousel:
    # Scenario: Another company's carousel is refused
    @pytest.mark.parametrize(
        ("path", "body"),
        [
            ("workflow/start", _START),
            ("workflow/resume", _RESUME),
            ("publish/instagram", {}),
        ],
    )
    async def test_a_foreign_carousel_gets_a_409(
        self, client: AsyncClient, path: str, body: dict[str, object]
    ) -> None:
        project_id = str((await _create(client))["id"])
        await _store_profile(project_id, _INSURANCE)

        response = await client.post(f"{_URL}/{project_id}/{path}", json=body)

        assert response.status_code == 409, response.text
        assert response.json() == {"detail": _FOREIGN, "code": _FOREIGN}

    # Scenario: Old carousels keep working
    async def test_an_old_carousel_reads_as_before_and_is_not_rewritten(
        self, client: AsyncClient
    ) -> None:
        project_id = str((await _create(client))["id"])
        await _store_profile(project_id, None)

        response = await client.get(f"{_URL}/{project_id}")

        assert response.status_code == 200
        assert response.json()["business_profile_key"] is None
        assert (await _row(project_id)).business_profile_key is None

    # Scenario: A new carousel stores the deployment's profile
    async def test_an_entity_update_never_changes_the_stored_profile(
        self, client: AsyncClient
    ) -> None:
        project_id = str((await _create(client))["id"])
        async with get_session_maker()() as session:
            model = await session.get(CarouselProjectModel, project_id)
            assert model is not None
            entity = model.to_entity()
            entity.business_profile_key = _INSURANCE
            entity.business_profile_snapshot = None
            model.update_from_entity(entity)
            await session.commit()

        row = await _row(project_id)
        assert row.business_profile_key == "pedro"
        assert row.business_profile_snapshot is not None
