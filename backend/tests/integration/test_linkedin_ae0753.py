"""Connect a LinkedIn profile and publish a carousel on it, over HTTP.

Gherkin: tests/features/linkedin_ae0753.feature
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import create_async_engine

import rag_backend.infrastructure.database.config as db_config
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.models import (
    LinkedInConnectionModel,
    LinkedInVisitModel,
)
from rag_backend.modules.linkedin import running_senders
from tests.integration.conftest import create_test_user
from tests.integration.linkedin_support import (
    TEXT_EN,
    TEXT_PT,
    Studio,
    run_update,
    set_up,
    stored_connection,
    studio_of,
    worker_tick,
)
from tests.support.company_users import company_user, signed_in
from tests.support.fake_linkedin import (
    POST,
    TOKEN,
    FakeLinkedIn,
    losing,
    refusing,
)
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_PAGE = f"https://www.linkedin.com/feed/update/{POST}/"


@pytest.fixture
def linkedin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[FakeLinkedIn]:
    """Three studios on one deployment, with a LinkedIn from memory."""
    fake = FakeLinkedIn()
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    set_up(monkeypatch, fake)
    limiter.reset()
    yield fake
    limiter.reset()
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
async def own_connections(client: AsyncClient, tmp_path: Path) -> AsyncIterator[None]:
    """A file as the database, so that a sender and a request do not share one."""
    memory = db_config.c_engine
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/studio.sqlite")
    async with engine.begin() as connection:
        await connection.run_sync(db_config.Base.metadata.create_all)
    db_config.c_engine = engine
    yield
    await running_senders()
    db_config.c_engine = memory
    await engine.dispose()


@pytest.fixture
async def studio(
    client: AsyncClient, linkedin: FakeLinkedIn, tmp_path: Path, own_connections: None
) -> Studio:
    """The personal studio with an approved carousel."""
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    return await studio_of(client, linkedin, (owner, None, tmp_path))


@pytest.fixture
async def ready(studio: Studio) -> Studio:
    """The same with a connected profile."""
    assert (await studio.connect()).status_code == 200
    studio.linkedin.requests.clear()
    return studio


def _in(**time: int) -> str:
    return (datetime.now(UTC) + timedelta(**time)).isoformat()


# Scenario: A profile is connected
async def test_a_profile_is_connected(
    studio: Studio, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    assert (await studio.shown())["connection"] is None

    connected = await studio.connect()

    assert connected.status_code == 200
    shown = (await studio.shown())["connection"]
    assert shown == connected.json()
    assert (shown["name"], shown["ended"], shown["ends_soon"]) == (
        "Ana Souza",
        False,
        False,
    )
    stored = await stored_connection()
    assert stored is not None
    assert TOKEN not in stored.encrypted_token
    assert TOKEN not in connected.text + caplog.text


# Scenario: A return that is not theirs is refused
async def test_a_return_works_once_and_for_its_person(
    studio: Studio, client: AsyncClient
) -> None:
    other = await create_test_user("other@integration.test", UserRole.ADMIN)
    thief = Studio(client, studio.linkedin, other, "", signed_in(other))
    state = await studio.start()
    for refused in (await thief.come_back(state), await studio.come_back("made-up")):
        assert (refused.status_code, refused.json()["detail"]) == (409, "state_invalid")
    assert studio.linkedin.requests == []

    assert (await studio.come_back(state)).status_code == 200
    again = await studio.come_back(state)
    assert again.json()["detail"] == "state_invalid"


async def test_an_old_return_or_one_of_another_company_is_refused(
    studio: Studio,
) -> None:
    for changed in (
        {"started_at": datetime.now(UTC) - timedelta(minutes=11)},
        {"company_key": TEST_COMPANY},
    ):
        state = await studio.start()
        await run_update(update(LinkedInVisitModel).values(**changed))
        refused = await studio.come_back(state)
        assert refused.json()["detail"] == "state_invalid"
    assert await stored_connection() is None


# Scenario: Without the permission to post nothing is connected
async def test_without_the_permission_nothing_is_connected(studio: Studio) -> None:
    studio.linkedin.scope = "openid,profile"
    refused = await studio.connect()
    assert (refused.status_code, refused.json()["detail"]) == (
        409,
        "permission_missing",
    )
    assert await stored_connection() is None


# Scenario: Each company has its own connection
async def test_each_company_has_its_own_connection(
    ready: Studio, client: AsyncClient, tmp_path: Path
) -> None:
    member = await company_user(NEW_COMPANY)
    company = await studio_of(client, ready.linkedin, (member, NEW_COMPANY, tmp_path))
    assert (await company.shown())["connection"] is None
    refused = await company.publish()
    assert refused.json()["detail"] == "not_connected"

    ready.linkedin.member = "m2"
    assert (await company.connect()).status_code == 200
    assert (await company.disconnect()).status_code == 204
    assert (await company.shown())["connection"] is None
    assert (await ready.shown())["connection"] is not None
    stranger = Studio(client, ready.linkedin, member, ready.project_id, company.headers)
    assert (await stranger.publish()).status_code in {403, 404}
    assert ready.linkedin.posts == []


# Scenario: Nothing goes out by itself
async def test_nothing_goes_out_by_itself(ready: Studio) -> None:
    assert await worker_tick() == 0
    assert (await ready.post())["state"] == "none"
    assert ready.linkedin.requests == []


# Scenario: Publish now
@pytest.mark.parametrize(
    ("language", "text", "title", "sent"),
    [
        ("pt", TEXT_PT, "Título", r"Texto em português {hashtag|\#|IA}"),
        ("en", TEXT_EN, "Title", TEXT_EN),
    ],
)
async def test_publish_now(
    ready: Studio, language: str, text: str, title: str, sent: str
) -> None:
    answer = await ready.publish(language=language, text=text)
    assert (answer.status_code, answer.json()["post"]["state"]) == (200, "scheduled")

    post = await ready.post(language)

    assert (post["state"], post["address"], post["problem"]) == (
        "published",
        _PAGE,
        None,
    )
    (posted,) = ready.linkedin.posts
    assert posted["commentary"] == sent
    assert posted["content"]["media"]["title"] == title
    (file,) = ready.linkedin.files
    assert file.startswith(b"%PDF")
    other = "en" if language == "pt" else "pt"
    assert (await ready.post(other))["state"] == "none"
    assert await ready.notices() == 0


# Scenario: Pressed twice
async def test_pressed_twice_it_is_posted_once(ready: Studio) -> None:
    await ready.publish()
    second = await ready.publish()
    await running_senders()
    third = await ready.publish(looked=True)
    assert second.status_code in {200, 409}
    assert (third.status_code, third.json()["detail"]) == (409, "already_sent")
    assert await worker_tick() == 0
    assert len(ready.linkedin.posts) == 1


# Scenario: Scheduled
async def test_a_scheduled_post_goes_out_at_its_time(ready: Studio) -> None:
    answer = await ready.publish(at=_in(days=2))
    assert answer.json()["post"]["state"] == "scheduled"
    assert await worker_tick() == 0
    assert ready.linkedin.requests == []

    moved = await ready.publish(at=_in(days=3))
    assert moved.status_code == 200
    await ready.change_post(scheduled_at=datetime.now(UTC))
    assert await worker_tick() == 1
    assert (await ready.post())["state"] == "published"
    assert await worker_tick() == 0
    assert len(ready.linkedin.posts) == 1


# Scenario: Taken back
async def test_a_scheduled_post_is_taken_back(ready: Studio) -> None:
    await ready.publish(at=_in(days=2))
    cancelled = await ready.cancel()
    assert cancelled.json()["post"]["state"] == "none"
    assert (await ready.cancel()).json()["detail"] == "not_scheduled"
    await ready.publish()
    assert (await ready.post())["state"] == "published"
    assert (await ready.cancel()).json()["detail"] == "not_scheduled"


# Scenario: A time that does not work
@pytest.mark.parametrize(
    ("time", "problem"),
    [
        ({"minutes": -1}, "time_past"),
        ({"days": 31}, "time_too_far"),
        ({"days": 20}, "connection_ends_before"),
    ],
)
async def test_a_time_that_does_not_work(
    ready: Studio, time: dict[str, int], problem: str
) -> None:
    ends = datetime.now(UTC) + timedelta(days=5)
    await run_update(update(LinkedInConnectionModel).values(ends_at=ends))
    assert (await ready.shown())["connection"]["ends_soon"] is True
    refused = await ready.publish(at=_in(**time))
    assert (refused.status_code, refused.json()["detail"]) == (409, problem)
    assert (await ready.post())["state"] == "none"


async def test_a_time_needs_its_zone(ready: Studio) -> None:
    assert (await ready.publish(at="2027-01-01T10:00:00")).status_code == 422


# Scenario: What may not be posted
@pytest.mark.parametrize(
    ("changed", "problem"),
    [
        ({"workflow_status": "draft"}, "not_approved"),
        ({"status": "failed"}, "not_ready"),
        ({"archived_at": datetime.now(UTC)}, "not_ready"),
        ({"needs_republish_since": datetime.now(UTC)}, "not_ready"),
        ({"output_dir": "/nowhere"}, "not_ready"),
        ({"linkedin_post_pt": None}, "text_missing"),
        ({"linkedin_post_pt": "a" * 3001}, "text_too_long"),
        ({"linkedin_post_pt": "Mudou"}, "text_not_saved"),
    ],
)
async def test_what_may_not_be_posted(
    ready: Studio, changed: dict[str, object], problem: str
) -> None:
    await ready.change(**changed)
    refused = await ready.publish()
    assert (refused.status_code, refused.json()["detail"]) == (409, problem)
    assert (await ready.post())["state"] == "none"
    assert ready.linkedin.requests == []


# Scenario: The carousel changed before its time
async def test_the_approval_is_read_again_at_the_time(ready: Studio) -> None:
    await ready.publish(at=_in(days=2))
    await ready.change(workflow_status="draft")
    await ready.change_post(scheduled_at=datetime.now(UTC))
    await worker_tick()
    post = await ready.post()
    assert (post["state"], post["problem"]) == ("failed", "not_approved")
    assert ready.linkedin.requests == []
    assert await ready.notices() == 1


async def test_a_disconnected_profile_gets_no_scheduled_post(ready: Studio) -> None:
    await ready.publish(at=_in(days=2))
    await ready.disconnect()
    await ready.change_post(scheduled_at=datetime.now(UTC))
    await worker_tick()
    assert (await ready.post())["problem"] == "not_connected"


# Scenario: LinkedIn refuses
async def test_after_a_refusal_it_may_be_tried_again(ready: Studio) -> None:
    working = ready.linkedin.on_post
    ready.linkedin.on_post = refusing(422)
    await ready.publish()
    post = await ready.post()
    assert (post["state"], post["problem"]) == ("failed", "refused")
    assert await ready.notices() == 1

    ready.linkedin.on_post = working
    assert (await ready.publish()).status_code == 200
    assert (await ready.post())["state"] == "published"


# Scenario: The connection ended
async def test_a_token_linkedin_no_longer_takes(ready: Studio) -> None:
    ready.linkedin.on_start = refusing(401)
    await ready.publish()
    assert (await ready.post())["problem"] == "connection_ended"
    assert (await ready.shown())["connection"]["ended"] is True
    refused = await ready.publish()
    assert refused.json()["detail"] == "connection_ended"

    ready.linkedin.on_start = None
    await ready.connect()
    await ready.publish()
    assert (await ready.post())["state"] == "published"


# Scenario: The answer got lost
async def test_after_a_lost_answer_the_person_looks_first(ready: Studio) -> None:
    working = ready.linkedin.on_post
    ready.linkedin.on_post = losing(httpx.ReadTimeout)
    await ready.publish()
    assert (await ready.post())["state"] == "unknown"
    ready.linkedin.on_post = working
    refused = await ready.publish()
    assert (refused.status_code, refused.json()["detail"]) == (409, "look_first")
    assert await worker_tick() == 0
    assert len(ready.linkedin.posts) == 1

    assert (await ready.publish(looked=True)).status_code == 200
    assert (await ready.post())["state"] == "published"


# Scenario: The server stopped in between
@pytest.mark.parametrize(
    ("posting", "state", "problem"),
    [(False, "failed", "interrupted"), (True, "unknown", None)],
)
async def test_a_sender_that_went_away(
    ready: Studio, posting: bool, state: str, problem: str | None
) -> None:
    await ready.publish(at=_in(days=2))
    claimed = datetime.now(UTC) - timedelta(minutes=14)
    await ready.change_post(
        state="publishing",
        claim_id="gone",
        claimed_at=claimed,
        posting_at=claimed if posting else None,
    )
    assert await worker_tick() == 0
    await ready.change_post(claimed_at=claimed - timedelta(minutes=2))
    assert await worker_tick() == 1
    post = await ready.post()
    assert (post["state"], post["problem"]) == (state, problem)
    assert await ready.notices() == 1
    assert ready.linkedin.requests == []


# Scenario: LinkedIn is not set up
async def test_without_the_app_it_is_not_offered(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "")
    get_settings.cache_clear()
    shown = await studio.shown()
    assert (shown["offered"], shown["connection"]) == (False, None)
    assert (await studio.publish()).json()["detail"] == "not_set_up"
    refused = await studio.come_back("x")
    assert (refused.status_code, refused.json()["detail"]) == (409, "not_set_up")


async def test_a_visitor_reaches_nothing(studio: Studio, client: AsyncClient) -> None:
    nobody = Studio(
        client,
        studio.linkedin,
        studio.user,
        studio.project_id,
        {"Authorization": ""},
    )
    assert (await nobody.publish()).status_code == 401
    assert (await nobody.come_back("x")).status_code == 401
    assert (await nobody.disconnect()).status_code == 401
