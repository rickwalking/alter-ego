"""Saved covers with a company's daily carousels and its list of allowed paths.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from rag_backend.api.dependencies import company_choice
from rag_backend.domain.models import CarouselStatus, UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CompanyUsageModel
from rag_backend.modules.studio_companies.domain.limits import Period, Used
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.cover_generation_support import THESIS, install_renders
from tests.integration.hook_photo_support import hook_photo_id
from tests.integration.saved_cover_support import (
    CoverSeed,
    asset_row,
    carousel,
    new_carousel,
    save_cover,
)
from tests.support.company_users import company_user, signed_in
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_CAROUSELS = "/api/carousels"
_URL = f"{_CAROUSELS}/saved-covers"
_LIMIT = 1
_BODY = {
    "topic": "T",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}


@pytest.fixture(autouse=True)
def limited(monkeypatch: pytest.MonkeyPatch, asset_dirs: Path) -> Iterator[None]:
    """The personal deployment with one company and one carousel a day."""
    del asset_dirs
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    monkeypatch.setenv("COMPANY_DAILY_CAROUSEL_LIMIT", str(_LIMIT))
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _used_up() -> None:
    async with get_session_maker()() as session:
        session.add(
            CompanyUsageModel(
                company_key=TEST_COMPANY,
                kind=Used.CAROUSELS.value,
                starts_on=Period.at(datetime.now(UTC)).day,
                used=_LIMIT,
            )
        )
        await session.commit()


async def _counted() -> list[int]:
    async with get_session_maker()() as session:
        of_company = CompanyUsageModel.company_key == TEST_COMPANY
        daily = CompanyUsageModel.kind == Used.CAROUSELS.value
        return list(
            await session.scalars(
                select(CompanyUsageModel.used).where(of_company, daily)
            )
        )


# Scenario: Saved covers and the daily carousels of a company
async def test_a_saved_cover_is_chosen_after_the_last_carousel_of_the_day(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    install_renders(monkeypatch)
    member = await company_user()
    client.headers.update(signed_in(member))
    cover = await save_cover(
        CoverSeed(owner_id=str(member.id), color=1, company=TEST_COMPANY)
    )
    finished = await new_carousel(
        str(member.id),
        business_profile_key=TEST_COMPANY,
        status=CarouselStatus.COMPLETED.value,
        lock_version=4,
    )
    await _used_up()
    assert (await client.post(_CAROUSELS, json=_BODY)).status_code == 429

    chosen = await client.put(
        f"{_CAROUSELS}/{finished}/cover",
        json={"asset_id": cover, "expected_version": 4},
    )

    assert chosen.status_code == 200, chosen.text
    shown = (await carousel(finished)).slide_cover
    assert shown is not None
    assert shown["asset_id"] == cover
    assert await _counted() == [_LIMIT]


# Scenario: Saved covers and the daily carousels of a company
async def test_a_request_refused_for_its_cover_takes_no_place(
    client: AsyncClient,
) -> None:
    client.headers.update(signed_in(await company_user()))

    refused = await client.post(
        _CAROUSELS, json={**_BODY, "saved_cover_id": str(uuid4())}
    )

    assert refused.status_code == 422, refused.text
    assert await _counted() == []
    assert (await client.post(_CAROUSELS, json=_BODY)).status_code == 201


# Scenario: Saved covers and the daily carousels of a company
async def test_the_owner_creates_with_a_saved_cover_when_a_company_has_none_left(
    client: AsyncClient,
) -> None:
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    client.headers.update(auth_headers_for(owner))
    cover = await save_cover(CoverSeed(owner_id=str(owner.id), color=1))
    await _used_up()

    created = await client.post(
        _CAROUSELS,
        json={
            **_BODY,
            "content_mode": "pov",
            "pov_thesis": THESIS,
            "hook_asset_id": await hook_photo_id(client),
            "saved_cover_id": cover,
        },
    )

    assert created.status_code == 201, created.text
    shown = (await carousel(created.json()["id"])).slide_cover
    assert shown is not None
    assert shown["asset_id"] == cover
    assert await _counted() == [_LIMIT]


# Scenario: The saved covers are closed to a company until they are allowed
async def test_the_library_is_closed_when_its_path_is_not_listed(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    member = await company_user()
    client.headers.update(signed_in(member))
    cover = await save_cover(
        CoverSeed(owner_id=str(member.id), color=1, company=TEST_COMPANY)
    )
    assert (await client.get(_URL)).status_code == 200
    listed = tuple(path for path in company_choice.MEMBER_PATHS if path != _CAROUSELS)
    monkeypatch.setattr(company_choice, "MEMBER_PATHS", listed)

    for response in (
        await client.get(_URL),
        await client.get(f"{_URL}/{cover}/image"),
        await client.patch(f"{_URL}/{cover}", json={"hidden": True}),
    ):
        assert response.status_code == 403, response.text
    assert (await asset_row(cover)).hidden_at is None
