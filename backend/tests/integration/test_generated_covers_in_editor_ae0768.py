"""Put a cover generated earlier on a slide, over HTTP.

Gherkin: tests/features/generated_covers_in_editor_ae0768.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
from httpx import Response

from rag_backend.api.routes.carousels import slide_editor_library
from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.saved_cover_support import CoverSeed, generations, save_cover
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _own_library(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.setenv("CAROUSEL_CREATOR_ASSETS_DIR", str(tmp_path / "library"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


async def _personal(studio: Studio) -> tuple[Page, str]:
    """A personal carousel opened by its owner, and the owner's id."""
    page = await studio.page(None)
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        row.owner_id = str(owner.id)
        await session.commit()
    page.headers = auth_headers_for(owner)
    await page.load()
    return page, str(owner.id)


async def _find(page: Page, offset: int = 0) -> Json:
    answer = await page.client.get(
        f"{page.url}/picture-choices",
        params={"source": "covers", "offset": offset},
        headers=page.headers,
    )
    assert answer.status_code == 200, answer.text
    return cast(Json, answer.json())


def _names(found: Json) -> list[str]:
    return [
        str(each["name"])
        for group in cast(list[Json], found["groups"])
        for each in cast(list[Json], group["pictures"])
    ]


async def _choose(page: Page, name: str) -> Response:
    return await page.client.post(
        f"{page.url}/picture-choices",
        json={"carousel_id": None, "name": name},
        headers=page.headers,
    )


# Scenario: A generated cover is put on a slide
@pytest.mark.parametrize("company", [None, TEST_COMPANY, NEW_COMPANY])
async def test_one_slide_gets_the_cover(studio: Studio, company: str | None) -> None:
    page, owner = await _personal(studio)
    if company is not None:
        page = await studio.page(company)
    seed = CoverSeed(owner_id=owner, color=1, company=company)
    cover = await save_cover(seed)
    found = await _find(page)
    assert _names(found) == [cover]
    assert found["next_offset"] is None
    made = await generations()

    kept = await _choose(page, cover)
    assert kept.status_code == 200, kept.text
    picture = kept.json()["picture"]
    saved = await page.put({"index": 3, "look": {"backdrop": {"picture": picture}}})
    assert saved.status_code == 200, saved.text
    drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    if company is None:
        assert drawn.json()["page"].count(f"/files/images/chosen/{picture}") == 1
    assert (studio.folder / "images" / "chosen" / picture).is_file()
    assert await generations() == made


# Scenario: Many covers come a few at a time
async def test_more_covers_come_newest_first(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(slide_editor_library, "_COVERS_AT_ONCE", 2)
    page, owner = await _personal(studio)
    made = [await save_cover(CoverSeed(owner_id=owner, color=n)) for n in range(1, 6)]
    seen: list[str] = []
    offset: object = 0
    while offset is not None:
        found = await _find(page, cast(int, offset))
        assert len(_names(found)) <= 2
        seen += _names(found)
        offset = found["next_offset"]
    assert seen == made[::-1]


# Scenario: A cover a person hid
async def test_a_hidden_cover_stays_out(studio: Studio) -> None:
    page, owner = await _personal(studio)
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    hidden = await page.client.patch(
        f"/api/carousels/saved-covers/{cover}",
        json={"hidden": True},
        headers=page.headers,
    )
    assert hidden.status_code == 204, hidden.text
    assert _names(await _find(page)) == []
    assert (await _choose(page, cover)).status_code == 404


# Scenario: Covers of somebody else
async def test_covers_of_others_stay_out(studio: Studio) -> None:
    own, owner = await _personal(studio)
    personal = await save_cover(CoverSeed(owner_id=owner, color=1))
    company = await save_cover(CoverSeed(owner_id=owner, color=2, company=TEST_COMPANY))
    stranger = await save_cover(CoverSeed(owner_id="someone-else", color=3))
    sent = await save_cover(CoverSeed(owner_id=owner, color=4, generated=False))

    assert _names(await _find(own)) == [personal]
    for name in (company, stranger, sent, "not-an-id"):
        assert (await _choose(own, name)).status_code == 404

    page = await studio.page(TEST_COMPANY)
    assert _names(await _find(page)) == [company]
    assert (await _choose(page, personal)).status_code == 404

    other = await studio.page(NEW_COMPANY)
    assert _names(await _find(other)) == []
    assert (await _choose(other, company)).status_code == 404
