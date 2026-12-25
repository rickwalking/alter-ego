"""Covers made from a written scene, in the saved covers of their company.

Gherkin: tests/features/saved_covers_ae0688.feature. Skipped without a Postgres
``DATABASE_URL`` (CI sets one).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.domain.models.saved_cover import CoverShelf
from rag_backend.infrastructure.database.models import CarouselCreatorAssetModel
from rag_backend.modules.editorial.public import SavedCovers
from tests.integration.pg_schema_support import requires_postgres
from tests.integration.varied_covers_pg_support import IDEAS, CoverStack, cover_stack
from tests.support.served_companies import TEST_COMPANY

pytestmark = [pytest.mark.integration, requires_postgres]

_PERSONAL = "pedro"


async def _offered(stack: CoverStack, shelf: CoverShelf) -> list[str]:
    async with stack.sessions() as session:
        return [str(one.asset_id) for one in await SavedCovers(session).visible(shelf)]


# Scenario: A cover made from a written scene joins its company's library
@pytest.mark.parametrize("company", [_PERSONAL, TEST_COMPANY])
async def test_a_scene_cover_is_saved_for_the_company_of_its_carousel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, company: str
) -> None:
    async with cover_stack(tmp_path, monkeypatch) as stack:
        owner = await stack.owner(photos=3)
        project_id = await stack.carousel(owner)
        generation_id = await stack.start(project_id)
        await stack.move(project_id, company)
        await stack.tasks.pop()()

        row = await stack.row(generation_id)
        async with stack.sessions() as session:
            asset = await session.get(CarouselCreatorAssetModel, row.result_asset_id)
        assert asset is not None
        assert f"Clothes: {IDEAS[0]['wardrobe']}" in stack.editor.jobs[0].prompt
        assert asset.business_profile_key == company
        shelves = {
            _PERSONAL: CoverShelf(company=_PERSONAL, owner_id=owner),
            TEST_COMPANY: CoverShelf(company=TEST_COMPANY, owner_id=None),
        }
        for key, shelf in shelves.items():
            expected = [asset.id] if key == company else []
            assert await _offered(stack, shelf) == expected
