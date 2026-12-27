"""A published carousel is taken off the site and everything else stays.

Feature: backend/tests/features/carousel_off_the_site_ae0750.feature
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.blog_post import BlogPostOrigin, BlogPostStatus
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus, User, UserRole
from rag_backend.modules.autopilot.domain.owner_ports import ReleaseCommand
from rag_backend.modules.autopilot.infrastructure.carousel_release import (
    PublishingCarouselReleaser,
)
from rag_backend.modules.publishing import load_instagram_publish_target
from tests.blog_v2_support import v2_content
from tests.integration.carousel_consolidation.helpers import (
    auth_header,
    create_carousel,
    create_minimal_carousel_artifacts,
    create_user,
    set_carousel_status,
    set_workflow_status,
)

_CHANGED_BY_A_REMOVAL = frozenset({"is_public", "updated_at", "design_tokens"})
"""The design tokens name the pictures' addresses: the owner's own once it is off."""


@dataclass(frozen=True)
class Site:
    """One finished, approved carousel and its owner."""

    client: AsyncClient
    owner: User
    project_id: str

    async def act(self, action: str, user: User | None = None) -> Response:
        return await self.client.post(
            f"/api/carousels/{self.project_id}/{action}",
            headers=auth_header(user or self.owner),
        )

    async def carousel(self) -> dict[str, object]:
        answer = await self.client.get(
            f"/api/carousels/{self.project_id}", headers=auth_header(self.owner)
        )
        return dict(answer.json())

    async def status(self, path: str) -> int:
        answer = await self.client.get(f"/api/carousels/{self.project_id}/{path}")
        return answer.status_code

    async def listed(self) -> bool:
        answer = await self.client.get("/api/carousels", params={"public": "true"})
        return self.project_id in {item["id"] for item in answer.json()["items"]}


async def _site(client: AsyncClient, name: str) -> Site:
    owner = await create_user(f"{name}@example.com", UserRole.EDITOR)
    project_id = await create_carousel(owner)
    await create_minimal_carousel_artifacts(project_id)
    await set_workflow_status(project_id, WORKFLOW_STATUS_APPROVED_FOR_PUBLISH)
    await set_carousel_status(project_id, CarouselStatus.COMPLETED)
    return Site(client, owner, project_id)


async def _published(client: AsyncClient, name: str) -> Site:
    site = await _site(client, name)
    assert (await site.act("publish")).status_code == 200
    assert await site.listed()
    assert await site.status("public") == 200
    return site


async def _off(client: AsyncClient, name: str) -> Site:
    site = await _published(client, name)
    assert (await site.act("unpublish")).status_code == 200
    return site


@pytest.mark.asyncio
async def test_nobody_finds_it(client: AsyncClient) -> None:
    """Scenario: Off the site nobody finds the carousel"""
    site = await _published(client, "off-hidden")

    answer = await site.act("unpublish")

    assert answer.status_code == 200
    assert answer.json()["is_public"] is False
    assert not await site.listed()
    assert await site.status("public") == 404


@pytest.mark.asyncio
async def test_everything_else_stays(client: AsyncClient) -> None:
    """Scenario: Taking it off changes nothing else"""
    site = await _published(client, "off-same")
    before = await site.carousel()

    await site.act("unpublish")

    after = await site.carousel()
    changed = {key for key in before if before[key] != after[key]}
    assert changed <= _CHANGED_BY_A_REMOVAL


@pytest.mark.asyncio
async def test_it_comes_back(client: AsyncClient) -> None:
    """Scenario: Published again it is back at the same address"""
    from rag_backend.infrastructure.database.config import get_session_maker

    site = await _off(client, "off-back")

    assert (await site.act("publish")).status_code == 200

    assert await site.status("public") == 200
    assert await site.listed()
    async with get_session_maker()() as session:
        assert await _removals(session, site.project_id) == 0


@pytest.mark.asyncio
async def test_the_scheduled_post_goes_out(client: AsyncClient) -> None:
    """Scenario: A scheduled Instagram post still goes out"""
    from rag_backend.infrastructure.database.config import get_session_maker

    site = await _off(client, "off-instagram")

    assert await site.status("slide-images/pt/slide_1.jpg") == 200
    async with get_session_maker()() as session:
        target = await load_instagram_publish_target(session, site.project_id)
        released = await PublishingCarouselReleaser(session).release(
            ReleaseCommand(project_id=site.project_id)
        )
    assert target is not None
    assert target.is_public is True
    assert released is True
    assert await site.status("public") == 404


@pytest.mark.asyncio
async def test_the_blog_post_stays(client: AsyncClient) -> None:
    """Scenario: Its blog post stays online"""
    site = await _published(client, "off-blog")
    post_id = await _blog_post(site.project_id)
    address = f"/api/public/blog-posts/{post_id}"
    assert (await client.get(address)).status_code == 200

    await site.act("unpublish")

    assert (await client.get(address)).status_code == 200


@pytest.mark.asyncio
async def test_a_second_request(client: AsyncClient) -> None:
    """Scenario: A second request changes nothing"""
    from rag_backend.infrastructure.database.config import get_session_maker

    site = await _off(client, "off-twice")
    before = await site.carousel()

    assert (await site.act("unpublish")).status_code == 200

    assert await site.carousel() == before
    async with get_session_maker()() as session:
        assert await _removals(session, site.project_id) == 1


@pytest.mark.asyncio
async def test_never_published(client: AsyncClient) -> None:
    """Scenario: A carousel that was never published keeps everything private"""
    site = await _site(client, "off-never")
    post_id = await _blog_post(site.project_id)

    assert (await site.act("unpublish")).status_code == 200

    assert await site.status("slide-images/pt/slide_1.jpg") == 404
    address = f"/api/public/blog-posts/{post_id}"
    assert (await client.get(address)).status_code == 404


@pytest.mark.asyncio
async def test_somebody_else(client: AsyncClient) -> None:
    """Scenario: Somebody else cannot take it off"""
    site = await _published(client, "off-owner")
    stranger = await create_user("off-stranger@example.com", UserRole.EDITOR)

    assert (await site.act("unpublish", stranger)).status_code == 403
    visitor = await client.post(f"/api/carousels/{site.project_id}/unpublish")
    assert visitor.status_code == 401

    assert await site.status("public") == 200


async def _blog_post(project_id: str) -> str:
    """A finished blog post made from the carousel."""
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models import BlogPostModel

    post_id = str(uuid4())
    async with get_session_maker()() as session:
        session.add(
            BlogPostModel(
                id=post_id,
                title="From the carousel",
                slug=f"slug-{post_id}",
                status=BlogPostStatus.PUBLISHED.value,
                origin=BlogPostOrigin.CAROUSEL.value,
                project_id=project_id,
                content=v2_content("Body"),
                published_at=datetime.now(UTC),
            )
        )
        await session.commit()
    return post_id


async def _removals(session: AsyncSession, project_id: str) -> int:
    from rag_backend.infrastructure.database.models import CarouselSiteRemovalModel

    count = await session.scalar(
        select(func.count()).where(CarouselSiteRemovalModel.project_id == project_id)
    )
    return int(count or 0)
