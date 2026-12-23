"""Every publish path refuses a carousel its business profile did not clear.

Gherkin: tests/features/profile_publication_guard_ae0658.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.notification_service import NotificationService
from rag_backend.application.services.scheduled_publish_service import (
    ScheduledPublishService,
)
from rag_backend.application.services.workflow_event_service import (
    WorkflowEventService,
)
from rag_backend.domain.constants.blog_post import BlogPostOrigin, BlogPostStatus
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus, User, UserRole
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import BlogPostModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.workflow_audit_log import (
    WorkflowAuditLogModel,
)
from rag_backend.modules.autopilot.application.owner_approval import (
    FinalReviewApproval,
)
from rag_backend.modules.autopilot.application.publish_job import (
    InstagramPublishJob,
    PublishJobDependencies,
)
from rag_backend.modules.autopilot.application.schedule_steps import refusal_text
from rag_backend.modules.autopilot.application.site_scheduled_publish import (
    SiteScheduledPublishDeps,
    SiteScheduledPublishSweep,
)
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.infrastructure.carousel_release import (
    PublishingCarouselReleaser,
)
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.business_profile import (
    BusinessProfile,
    build_business_profile_resolver,
)
from rag_backend.modules.business_profile.domain.snapshot import freeze
from tests.blog_v2_support import v2_content
from tests.integration.carousel_consolidation.helpers import (
    auth_header,
    create_carousel,
    create_minimal_carousel_artifacts,
    create_user,
    seed_carousel_blog_row,
    set_carousel_status,
    set_workflow_status,
)
from tests.support.insurance_deployment import INSURANCE_KEY, serve_insurance
from tests.support.publication import set_publication
from tests.unit.modules.autopilot.test_instagram_publish_job import (
    _Claims,
    _Clock,
    _Gateway,
    _Notifier,
    _Repo,
    _run,
)
from tests.unit.modules.autopilot.test_site_scheduled_publish_ae0643 import _Store

_CODE = "profile_publication_not_allowed"
_BASE_URL = "https://public.test"


def _profile(key: str) -> BusinessProfile:
    from rag_backend.infrastructure.config.settings import Settings

    return build_business_profile_resolver(Settings()).resolve(key)


async def _stamp(project_id: str, key: str) -> None:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, project_id)
        assert row is not None
        row.business_profile_key = key
        row.business_profile_snapshot = freeze(_profile(key))
        row.caption = "Legenda salva"
        await session.commit()


@dataclass(frozen=True)
class _Deck:
    owner: User
    id: str

    @property
    def headers(self) -> dict[str, str]:
        return auth_header(self.owner)


async def _deck(key: str, *, is_public: bool = False) -> _Deck:
    owner = await create_user(f"{uuid4()}@example.com", UserRole.EDITOR)
    project_id = await create_carousel(owner, is_public=is_public)
    await create_minimal_carousel_artifacts(project_id)
    await set_workflow_status(project_id, WORKFLOW_STATUS_APPROVED_FOR_PUBLISH)
    await set_carousel_status(project_id, CarouselStatus.COMPLETED)
    await _stamp(project_id, key)
    return _Deck(owner=owner, id=project_id)


@pytest.fixture
async def session(client: AsyncClient) -> AsyncIterator[AsyncSession]:
    del client
    async with get_session_maker()() as opened:
        yield opened


async def _refusals(subject_id: str) -> list[tuple[str, str]]:
    async with get_session_maker()() as opened:
        rows = await opened.scalars(
            select(WorkflowAuditLogModel).where(
                WorkflowAuditLogModel.aggregate_id == subject_id,
                WorkflowAuditLogModel.event_type == "publication.refused",
            )
        )
        return [
            (row.payload["code"], row.payload["business_profile_key"]) for row in rows
        ]


def _publish_button(client: AsyncClient, deck: _Deck) -> Awaitable[Response]:
    return client.post(
        f"/api/carousels/{deck.id}/publish/instagram", json={}, headers=deck.headers
    )


def _site_release(client: AsyncClient, deck: _Deck) -> Awaitable[Response]:
    return client.post(f"/api/carousels/{deck.id}/publish", headers=deck.headers)


def _picker(client: AsyncClient, deck: _Deck) -> Awaitable[Response]:
    at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    return client.put(
        f"/api/carousels/{deck.id}/publish/instagram/schedule",
        json={"scheduled_at": at},
        headers=deck.headers,
    )


# Scenario Outline: Insurance decks cannot be published
@pytest.mark.parametrize("path", [_publish_button, _site_release, _picker])
async def test_the_site_refuses_and_audits(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    path: Callable[[AsyncClient, _Deck], Awaitable[Response]],
) -> None:
    deck = await _deck(INSURANCE_KEY)
    serve_insurance(monkeypatch)
    response = await path(client, deck)

    assert response.status_code == 409, response.text
    assert response.json()["code"] == _CODE
    assert await _refusals(deck.id) == [(_CODE, INSURANCE_KEY)]
    async with get_session_maker()() as opened:
        row = await opened.get(CarouselProjectModel, deck.id)
        assert row is not None
        assert not row.is_public


# Scenario Outline: Insurance decks cannot be published
async def test_a_telegram_button_is_refused_before_the_approval(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    deck = await _deck(INSURANCE_KEY)
    serve_insurance(monkeypatch)
    editorial = MagicMock(resume=AsyncMock(), read_gate=AsyncMock())
    approval = FinalReviewApproval(
        editorial=editorial,
        release_port=PublishingCarouselReleaser(session),
        carousels=PublishingCarouselSource(session, _BASE_URL),
    )
    run = _run_for(deck)

    status = await approval.approve(run)
    assert status is ResumeStatus.PUBLICATION_REFUSED
    assert "não pode publicar" in refusal_text(status)
    editorial.resume.assert_not_awaited()
    assert await approval.release(run) is False
    await session.commit()
    assert await _refusals(deck.id) == [(_CODE, INSURANCE_KEY)] * 2


def _run_for(deck: _Deck):
    from dataclasses import replace

    return replace(_run(), carousel_project_id=deck.id)


async def _tick(session: AsyncSession, deck: _Deck) -> tuple[_Gateway, _Repo]:
    repo, gateway = _Repo(), _Gateway()
    run = _run_for(deck)
    repo.runs[run.run_id] = run
    job = InstagramPublishJob(
        PublishJobDependencies(
            runs=repo,
            source=PublishingCarouselSource(session, _BASE_URL),
            gateway=gateway,
            notifier=_Notifier(),
            clock=_Clock(),
            checkpoint=repo,
            claims=_Claims(),
        )
    )
    assert await job.tick() == 1
    await session.commit()
    return gateway, repo


# Scenario Outline: Insurance decks cannot be published
async def test_the_autopilot_fails_the_run_without_calling_instagram(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    deck = await _deck(INSURANCE_KEY, is_public=True)
    serve_insurance(monkeypatch)
    gateway, repo = await _tick(session, deck)

    assert gateway.opens == 0
    assert gateway.finishes == 0
    (run,) = repo.runs.values()
    assert (run.state, run.state_reason) == (AutopilotRunState.PUBLISH_FAILED, _CODE)
    assert await _refusals(deck.id) == [(_CODE, INSURANCE_KEY)]


@dataclass
class _Publisher:
    published: list[str] = field(default_factory=list)

    async def publish(self, command: object) -> object:
        self.published.append(command.project_id)
        return MagicMock(status="published", ig_post_id="1")


async def _due(session: AsyncSession, deck: _Deck) -> list[str]:
    publisher = _Publisher()
    clock = _Clock()
    sweep = SiteScheduledPublishSweep(
        SiteScheduledPublishDeps(
            store=_Store(rows={deck.id: clock.now()}),
            source=PublishingCarouselSource(session, _BASE_URL),
            publisher=publisher,
            lock=MagicMock(lock=AsyncMock()),
            checkpoint=session,
            clock=clock,
        )
    )
    await sweep.tick()
    return publisher.published


# Scenario: Publication turned off after the deck was scheduled
async def test_a_deck_scheduled_before_the_change_is_refused_when_due(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    deck = await _deck("pedro", is_public=True)
    assert await _due(session, deck) == [deck.id]

    set_publication(monkeypatch, enabled=False)
    assert await _due(session, deck) == []
    assert await _refusals(deck.id) == [(_CODE, "pedro")]
    gateway, _ = await _tick(session, deck)
    assert gateway.opens == 0


# Scenario: Personal publishing is unchanged
async def test_a_personal_deck_is_released_and_posted(
    client: AsyncClient, session: AsyncSession
) -> None:
    deck = await _deck("pedro")
    assert (await _site_release(client, deck)).status_code == 200
    gateway, repo = await _tick(session, deck)
    assert gateway.opens == 1
    (run,) = repo.runs.values()
    assert run.state is AutopilotRunState.PUBLISHED
    assert await _refusals(deck.id) == []


# Scenario: Unreadable snapshot
async def test_a_deck_without_a_readable_profile_is_refused(
    client: AsyncClient,
) -> None:
    deck = await _deck("pedro")
    async with get_session_maker()() as opened:
        row = await opened.get(CarouselProjectModel, deck.id)
        assert row is not None
        row.business_profile_snapshot = None
        await opened.commit()
    response = await _site_release(client, deck)
    assert response.status_code == 409
    assert response.json()["code"] == "carousel_profile_snapshot_unusable"
    assert await _refusals(deck.id) == [("carousel_profile_snapshot_unusable", "pedro")]


async def _public_views(client: AsyncClient, deck: _Deck) -> dict[str, int]:
    feed = await client.get("/api/carousels", params={"public": "true"})
    blog = await client.get("/api/public/blog-posts")
    viewer = await client.get(f"/api/carousels/{deck.id}/public")
    image = await client.get(f"/api/carousels/{deck.id}/slide-images/pt/slide_1.jpg")
    return {
        "feed": feed.json()["total"],
        "blog": blog.json()["total"],
        "viewer": viewer.status_code,
        "image": image.status_code,
    }


async def _hide_nothing(_: pytest.MonkeyPatch, __: _Deck) -> None:
    return None


async def _withdraw_now(monkeypatch: pytest.MonkeyPatch, _: _Deck) -> None:
    set_publication(monkeypatch, enabled=False)


async def _freeze_withdrawn(monkeypatch: pytest.MonkeyPatch, deck: _Deck) -> None:
    del monkeypatch
    profile = _profile("pedro")
    off = profile.publication.model_copy(update={"enabled": False})
    async with get_session_maker()() as opened:
        row = await opened.get(CarouselProjectModel, deck.id)
        assert row is not None
        row.business_profile_snapshot = freeze(
            profile.model_copy(update={"publication": off})
        )
        await opened.commit()


# Scenario: Public pages hide the decks of a profile that is not cleared
@pytest.mark.parametrize(
    ("change", "shown"),
    [(_hide_nothing, True), (_withdraw_now, False), (_freeze_withdrawn, False)],
)
async def test_public_pages_follow_the_clearance(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    change: Callable[[pytest.MonkeyPatch, _Deck], Awaitable[None]],
    shown: bool,
) -> None:
    deck = await _deck("pedro", is_public=True)
    await seed_carousel_blog_row(deck.id)
    await change(monkeypatch, deck)
    views = await _public_views(client, deck)
    assert (views["feed"], views["blog"]) == ((1, 1) if shown else (0, 0))
    assert (views["image"] == 200) is shown
    if not shown:
        assert views["viewer"] == 404


async def _approved_post(owner: User, *, due: bool = False) -> str:
    post_id = str(uuid4())
    async with get_session_maker()() as opened:
        row = BlogPostModel.from_entity({
            "id": post_id,
            "origin": BlogPostOrigin.STANDALONE.value,
            "title": "Post",
            "slug": post_id,
            "status": BlogPostStatus.APPROVED.value,
            "author_id": str(owner.id),
            "content": v2_content(),
        })
        if due:
            row.scheduled_publish_at = datetime.now(UTC) - timedelta(minutes=5)
        opened.add(row)
        await opened.commit()
    return post_id


async def _status(post_id: str) -> str:
    async with get_session_maker()() as opened:
        row = await opened.get(BlogPostModel, post_id)
        assert row is not None
        return str(row.status)


# Scenario: Blog posts of a deployment that is not cleared
@pytest.mark.parametrize("cleared", [True, False])
async def test_blog_posts_follow_the_clearance(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, cleared: bool
) -> None:
    owner = await create_user(f"{uuid4()}@example.com", UserRole.EDITOR)
    now, later, due = [
        await _approved_post(owner),
        await _approved_post(owner),
        await _approved_post(owner, due=True),
    ]
    if not cleared:
        serve_insurance(monkeypatch)
    headers = auth_header(owner)
    at = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    responses = [
        await client.post(f"/api/blog-posts/{now}/publish", headers=headers),
        await client.post(
            f"/api/blog-posts/{later}/schedule",
            json={"scheduled_publish_at": at},
            headers=headers,
        ),
    ]
    sweep = ScheduledPublishService(
        get_session_maker(), WorkflowEventService(None), NotificationService()
    )
    published = await sweep.process_due_posts()

    expected = 200 if cleared else 409
    assert [r.status_code for r in responses] == [expected] * 2, responses[0].text
    assert published == (1 if cleared else 0)
    wanted = BlogPostStatus.PUBLISHED if cleared else BlogPostStatus.APPROVED
    assert [await _status(post) for post in (now, due)] == [wanted.value] * 2
    refused = [] if cleared else [(_CODE, INSURANCE_KEY)]
    for post in (now, later, due):
        assert await _refusals(post) == refused


async def test_a_failed_audit_write_keeps_the_answer(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from rag_backend.modules.business_profile.infrastructure import publication_records

    def _down() -> object:
        raise RuntimeError("Database not initialized")

    deck = await _deck(INSURANCE_KEY)
    serve_insurance(monkeypatch)
    monkeypatch.setattr(publication_records, "get_session_maker", _down)
    response = await _site_release(client, deck)
    assert response.status_code == 409
    assert response.json()["code"] == _CODE
    monkeypatch.undo()
    assert await _refusals(deck.id) == []
