"""Public blog reads and the Story image follow the carousel's own profile.

Gherkin: tests/features/profile_publication_guard_ae0658.feature
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from httpx import AsyncClient

from rag_backend.api.routes import blog_post_images
from rag_backend.domain.constants.blog_post import BlogPostOrigin, BlogPostStatus
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import BlogPostModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import PublicationRefusedError
from rag_backend.modules.publishing.infrastructure.story_image_target import (
    prepare_story_image,
)
from tests.blog_v2_support import v2_content
from tests.integration.carousel_consolidation.test_profile_publication_guard_ae0658 import (
    _deck,
    _freeze_withdrawn,
    _hide_nothing,
    _withdraw_now,
)
from tests.support.insurance_deployment import INSURANCE_KEY, serve_insurance
from tests.support.publication import set_publication

_Change = Callable[[pytest.MonkeyPatch, object], Awaitable[None]]


async def _post(project_id: str | None) -> str:
    origin = BlogPostOrigin.CAROUSEL if project_id else BlogPostOrigin.STANDALONE
    post_id = str(uuid4())
    async with get_session_maker()() as opened:
        opened.add(
            BlogPostModel.from_entity({
                "id": post_id,
                "project_id": project_id,
                "origin": origin.value,
                "title": "Post",
                "slug": post_id,
                "status": BlogPostStatus.PUBLISHED.value,
                "content": v2_content(),
            })
        )
        await opened.commit()
    return post_id


async def _edit_snapshot(project_id: str, edit: Callable[[dict], None]) -> None:
    from copy import deepcopy

    async with get_session_maker()() as opened:
        row = await opened.get(CarouselProjectModel, project_id)
        assert row is not None
        changed = deepcopy(row.business_profile_snapshot)
        edit(changed)
        row.business_profile_snapshot = changed
        await opened.commit()


async def _damage(monkeypatch: pytest.MonkeyPatch, deck: object) -> None:
    del monkeypatch
    await _edit_snapshot(
        deck.id, lambda stored: stored.update(content_hash="sha256:other")
    )


@pytest.fixture
def stored_image(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> str:
    image = tmp_path / f"{uuid4()}.jpg"
    image.write_bytes(b"jpg")
    store = MagicMock(file_for=MagicMock(return_value=image))
    monkeypatch.setattr(blog_post_images, "blog_images_store", lambda: store)
    return image.name


# Scenario: Public pages hide the decks of a profile that is not cleared
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (_hide_nothing, 200),
        (_withdraw_now, 404),
        (_freeze_withdrawn, 404),
        (_damage, 404),
    ],
)
async def test_a_carousel_post_and_its_images(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    stored_image: str,
    change: _Change,
    expected: int,
) -> None:
    deck = await _deck("pedro", is_public=True)
    post = await _post(deck.id)
    await change(monkeypatch, deck)
    client.headers.pop("Authorization", None)
    detail = await client.get(f"/api/public/blog-posts/{post}")
    image = await client.get(f"/api/blog-images/{post}/{stored_image}")
    assert (detail.status_code, image.status_code) == (expected, expected)


# Scenario: Public pages hide the decks of a profile that is not cleared
async def test_the_images_of_an_insurance_deck_on_the_personal_deployment(
    client: AsyncClient, stored_image: str
) -> None:
    deck = await _deck(INSURANCE_KEY, is_public=True)
    post = await _post(deck.id)
    client.headers.pop("Authorization", None)
    image = await client.get(f"/api/blog-images/{post}/{stored_image}")
    assert image.status_code == 404


# Scenario: Blog posts of a deployment that is not cleared
@pytest.mark.parametrize("cleared", [True, False])
async def test_a_post_without_a_carousel(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    stored_image: str,
    cleared: bool,
) -> None:
    post = await _post(None)
    set_publication(monkeypatch, enabled=cleared)
    client.headers.pop("Authorization", None)
    listed = await client.get("/api/public/blog-posts")
    image = await client.get(f"/api/blog-images/{post}/{stored_image}")
    assert listed.json()["total"] == int(cleared)
    assert image.status_code == (200 if cleared else 404)


# Scenario: Unreadable snapshot
async def test_one_damaged_row_does_not_break_the_public_list(
    client: AsyncClient,
) -> None:
    shown = await _deck("pedro", is_public=True)
    damaged = await _deck("pedro", is_public=True)
    await _edit_snapshot(
        damaged.id,
        lambda stored: stored["profile"]["publication"].update(enabled="maybe"),
    )
    feed = (await client.get("/api/carousels", params={"public": "true"})).json()
    assert [item["id"] for item in feed["items"]] == [shown.id]


# Scenario Outline: Insurance decks cannot be published
async def test_a_story_image_is_refused(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    del client
    deck = await _deck(INSURANCE_KEY)
    serve_insurance(monkeypatch)
    async with get_session_maker()() as opened:
        with pytest.raises(PublicationRefusedError):
            await prepare_story_image(opened, deck.id)
