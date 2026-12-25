"""A company's own user and the saved covers.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response

from rag_backend.api.dependencies import company_choice
from rag_backend.domain.models import CarouselStatus, User, UserRole
from rag_backend.infrastructure.config.settings import get_settings
from tests.integration.conftest import create_test_user
from tests.integration.cover_generation_support import THESIS, install_renders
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

_URL = "/api/carousels/saved-covers"
_OTHER_COMPANY = "seguros-de-vida"


@dataclass(frozen=True)
class _Covers:
    """The signed-in member, and a cover of each company."""

    member: User
    mine: str
    personal: str
    other: str

    @property
    def foreign(self) -> tuple[str, str]:
        return self.personal, self.other


@pytest.fixture(autouse=True)
def companies(monkeypatch: pytest.MonkeyPatch, asset_dirs: Path) -> Iterator[None]:
    """The personal deployment, which also serves two companies."""
    del asset_dirs
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{_OTHER_COMPANY}")
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
async def covers(client: AsyncClient) -> _Covers:
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    member = await company_user()
    colleague = await company_user()
    rival = await company_user(_OTHER_COMPANY)
    client.headers.update(signed_in(member))
    return _Covers(
        member=member,
        mine=await save_cover(
            CoverSeed(owner_id=str(colleague.id), color=1, company=TEST_COMPANY)
        ),
        personal=await save_cover(CoverSeed(owner_id=str(owner.id), color=2)),
        other=await save_cover(
            CoverSeed(owner_id=str(rival.id), color=3, company=_OTHER_COMPANY)
        ),
    )


async def _listed(client: AsyncClient) -> list[str]:
    response = await client.get(_URL)
    assert response.status_code == 200, response.text
    return [item["asset_id"] for item in response.json()["items"]]


async def _mark(client: AsyncClient, asset_id: str, *, hidden: bool) -> Response:
    return await client.patch(f"{_URL}/{asset_id}", json={"hidden": hidden})


def _said(response: Response) -> tuple[int, str]:
    return response.status_code, response.text


# Scenario: A company's own user has only that company's covers
@pytest.mark.parametrize("cookie", [None, "pedro", _OTHER_COMPANY])
async def test_a_member_reads_only_their_companys_covers(
    client: AsyncClient, covers: _Covers, cookie: str | None
) -> None:
    if cookie is not None:
        client.cookies.set("studio_company", cookie)
    assert await _listed(client) == [covers.mine]
    assert (await client.get(f"{_URL}/{covers.mine}/image")).status_code == 200
    unknown = _said(await client.get(f"{_URL}/{uuid4()}/image"))
    assert unknown[0] == 404
    for asset_id in covers.foreign:
        assert _said(await client.get(f"{_URL}/{asset_id}/image")) == unknown
        photo = await client.get(f"/api/carousels/creator-assets/{asset_id}/image")
        assert photo.status_code == 403


# Scenario: A company's own user has only that company's covers
async def test_a_member_hides_only_their_companys_covers(
    client: AsyncClient, covers: _Covers
) -> None:
    unknown = _said(await _mark(client, str(uuid4()), hidden=True))
    assert unknown[0] == 404
    for asset_id in covers.foreign:
        assert _said(await _mark(client, asset_id, hidden=True)) == unknown
        assert (await asset_row(asset_id)).hidden_at is None
    assert (await _mark(client, covers.mine, hidden=True)).status_code == 204
    assert await _listed(client) == []
    assert (await _mark(client, covers.mine, hidden=False)).status_code == 204
    assert await _listed(client) == [covers.mine]


# Scenario: A company's own user has only that company's covers
async def test_a_member_chooses_only_their_companys_covers(
    client: AsyncClient, covers: _Covers, monkeypatch: pytest.MonkeyPatch
) -> None:
    renders = install_renders(monkeypatch)
    finished = await new_carousel(
        str(covers.member.id),
        business_profile_key=TEST_COMPANY,
        status=CarouselStatus.COMPLETED.value,
        lock_version=4,
    )
    base = f"/api/carousels/{finished}"
    options = await client.get(f"{base}/cover-options")
    assert [one["asset_id"] for one in options.json()["options"]] == [covers.mine]

    async def pick(asset_id: str) -> Response:
        body = {"asset_id": asset_id, "expected_version": 4}
        return await client.put(f"{base}/cover", json=body)

    unknown = _said(await pick(str(uuid4())))
    assert unknown[0] == 422
    for asset_id in covers.foreign:
        assert _said(await pick(asset_id)) == unknown
    assert renders == []
    assert (await carousel(finished)).slide_cover is None
    chosen = await pick(covers.mine)
    assert chosen.status_code == 200, chosen.text


# Scenario: A company's own user has only that company's covers
async def test_a_member_creates_nothing_with_a_foreign_cover(
    client: AsyncClient, covers: _Covers
) -> None:
    for asset_id in covers.foreign:
        for fields in (
            {"content_mode": "educational"},
            {"content_mode": "pov", "pov_thesis": THESIS, "hook_asset_id": asset_id},
        ):
            body = {
                "topic": "T",
                "audience": "Adultos",
                "niche": "Seguros",
                "saved_cover_id": asset_id,
                **fields,
            }
            refused = await client.post("/api/carousels", json=body)
            assert refused.status_code in {400, 403, 422}, refused.text
    assert (await client.get("/api/carousels")).json()["items"] == []


# Scenario: A company's own user has only that company's covers
async def test_a_member_never_reaches_the_carousel_of_another_company(
    client: AsyncClient, covers: _Covers
) -> None:
    for company in (None, _OTHER_COMPANY):
        project_id = await new_carousel(
            str(covers.member.id), business_profile_key=company
        )
        url = f"/api/carousels/{project_id}"
        assert (await client.get(f"{url}/cover-options")).status_code == 404
        body = {"asset_id": covers.mine, "expected_version": 1}
        assert (await client.put(f"{url}/cover", json=body)).status_code == 404


# Scenario: A company's own user has only that company's covers
async def test_an_unbound_request_never_reaches_the_personal_library(
    client: AsyncClient, covers: _Covers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(company_choice, "session_payload", lambda _connection: None)
    assert (await client.get(_URL)).status_code == 401
    assert (await _mark(client, covers.personal, hidden=True)).status_code == 401
