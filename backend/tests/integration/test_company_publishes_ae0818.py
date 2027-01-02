"""A company's carousel goes out through the company's own connection, and once.

Gherkin: tests/features/company_instagram_ae0818.feature
"""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient, Response

from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CompanyChannelModel
from rag_backend.modules.company_channels.automatic import AutomaticPublishing
from tests.integration.conftest import create_test_user
from tests.support.company_instagram import (
    CAPTION,
    CONNECTION,
    SITE,
    SLIDES,
    change_carousel,
    change_connection,
    channels,
    connected,
    connection_row,
    database_url,
    finished,
    later,
    publication_url,
    publish,
    rewind,
    state_of,
    work,
)
from tests.support.company_users import admin_headers, stored_carousel
from tests.support.fake_instagram import (
    OWNER_TOKEN,
    Call,
    FakeInstagram,
    graph_error,
    instagram,
    token_of,
)
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import LIMITS, no_request_limiter, studio_company

__all__ = ["channels", "companies", "database_url", "instagram"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("channels")]

_OURS, _OTHER = token_of("padaria"), token_of("outra")
_ACCOUNT, _SECOND = "17841111111111111", "17842222222222222"
_AUTOMATIC = f"{CONNECTION}/automatic"


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["detail"]


async def _automatic_round() -> None:
    await AutomaticPublishing(get_session_maker()).run()
    await work()


# Scenario: Publish now
async def test_publish_now(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    before = await state_of(client, company.headers, carousel)
    assert (before["state"], before["refusal"]) == (None, None)
    asked = await publish(client, company.headers, carousel)
    assert asked.status_code == 202, asked.text
    assert asked.json()["state"] == "waiting"
    assert not instagram.writes()

    assert await work() == 1
    account = instagram.accounts[_OURS]
    assert len(account.posts) == 1
    assert instagram.captions[account.posts[0]] == CAPTION
    assert len(instagram.pictures) == SLIDES
    seen = await state_of(client, company.headers, carousel)
    assert seen["state"] == "published"
    assert seen["permalink"] == (
        f"https://www.instagram.com/p/post-{account.posts[0]}/"
    )
    assert seen["published_at"]
    assert _said(await publish(client, company.headers, carousel)) == (
        409,
        "already_published",
    )
    assert await work() == 0


async def test_published_without_a_link(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    instagram.links = False
    await publish(client, company.headers, carousel)
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert (seen["state"], seen["permalink"]) == ("published", None)


# Scenario: No connection of its own
async def test_never_the_owners_token(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    made = await studio_company(client)
    assert get_settings().meta_ig_access_token.get_secret_value() == OWNER_TOKEN
    carousel = await finished(client, made.headers, channels)
    asked = await publish(client, made.headers, carousel)
    assert _said(asked) == (409, "instagram_not_connected")
    assert await work() == 0
    assert not instagram.calls


# Scenario: No connection of its own
@pytest.mark.parametrize("how", ["row", "disconnect", "sealed"])
async def test_a_due_post_without_a_connection(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, how: str
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    instagram.calls.clear()
    if how == "disconnect":
        await client.delete(CONNECTION, headers=company.headers)
    elif how == "sealed":
        await change_connection(company.key, sealed_token="not ours")
    else:
        async with get_session_maker()() as session:
            row = await session.get(CompanyChannelModel, (company.key, "instagram"))
            await session.delete(row)
            await session.commit()
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert seen["state"] == "failed"
    assert seen["problem"] == (
        "instagram_token_expired_or_invalid"
        if how == "sealed"
        else "instagram_not_connected"
    )
    assert not instagram.calls


# Scenario: A stored token moved to another company
async def test_a_token_in_another_row(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    first = await connected(client, instagram, _OURS, _ACCOUNT)
    second = await connected(client, instagram, _OTHER, _SECOND)
    row = await connection_row(first.key)
    assert row is not None
    await change_connection(second.key, sealed_token=row.sealed_token)
    carousel = await finished(client, second.headers, channels)
    await publish(client, second.headers, carousel)
    instagram.calls.clear()
    await work()
    assert not instagram.calls
    assert (await state_of(client, second.headers, carousel))["state"] == "failed"


# Scenario: Each company publishes with its own connection
async def test_each_with_its_own(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    first = await connected(client, instagram, _OURS, _ACCOUNT)
    second = await connected(client, instagram, _OTHER, _SECOND)
    for company in (first, second):
        carousel = await finished(
            client, company.headers, channels, caption=f"De {company.key}"
        )
        assert (await publish(client, company.headers, carousel)).status_code == 202
    instagram.calls.clear()
    assert await work() == 2
    assert instagram.tokens() == {_OURS, _OTHER}
    for company in (first, second):
        posts = instagram.accounts[company.token].posts
        assert [instagram.captions[post] for post in posts] == [f"De {company.key}"]
    assert not instagram.accounts[OWNER_TOKEN].posts


# Scenario: A carousel of another studio
async def test_another_studios_carousel(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    first = await connected(client, instagram, _OURS, _ACCOUNT)
    second = await connected(client, instagram, _OTHER, _SECOND)
    theirs = await finished(client, second.headers, channels)
    owner = await create_test_user("own@integration.test", UserRole.ADMIN)
    for carousel in (theirs, await stored_carousel(None, owner)):
        url = publication_url(carousel)
        for answer in (
            await client.get(url, headers=first.headers),
            await client.post(url, headers=first.headers),
            await client.put(url, json={"at": later(hours=1)}, headers=first.headers),
            await client.delete(url, headers=first.headers),
        ):
            assert _said(answer) == (404, "Carousel project not found")
    assert await work() == 0


# Scenario: A carousel of another studio
async def test_the_owner_in_their_own_studio(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    asked = await publish(client, await admin_headers(), carousel)
    assert _said(asked) == (409, "only_a_company_connects_a_channel")


# Scenario: Only an approved carousel
@pytest.mark.parametrize(
    ("values", "reason"),
    [
        ({"workflow_status": "awaiting_review"}, "carousel_not_approved"),
        ({"status": "exporting"}, "carousel_files_not_ready"),
        ({"output_dir": None}, "carousel_files_not_ready"),
        ({"caption": "  "}, "carousel_without_caption"),
    ],
)
async def test_what_is_not_ready(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    values: dict[str, object],
    reason: str,
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels, **values)
    assert (await state_of(client, company.headers, carousel))["refusal"] == reason
    assert _said(await publish(client, company.headers, carousel)) == (409, reason)
    plan = await client.put(
        publication_url(carousel),
        json={"at": later(hours=1)},
        headers=company.headers,
    )
    assert _said(plan) == (409, reason)
    assert not instagram.writes()


# Scenario: Only an approved carousel
async def test_approval_taken_back(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await client.put(
        publication_url(carousel),
        json={"at": later(hours=2)},
        headers=company.headers,
    )
    await change_carousel(carousel, workflow_status="awaiting_review")
    await rewind(carousel, timedelta(hours=3))
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert (seen["state"], seen["problem"]) == ("failed", "carousel_not_approved")
    assert not instagram.writes()


# Scenario: Only an approved carousel
async def test_approval_taken_back_while_it_is_prepared(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    """The last look is after the pictures were handed over and before the post."""
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)

    async def taken_back(_call: Call) -> None:
        if instagram.captions:
            await change_carousel(carousel, workflow_status="awaiting_review")

    instagram.after = taken_back
    await work()
    assert not instagram.accounts[_OURS].posts
    seen = await state_of(client, company.headers, carousel)
    assert seen["problem"] == "carousel_not_approved"


# Scenario: Publish at a time
async def test_scheduled_moved_and_cancelled(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    url = publication_url(carousel)
    nothing = await client.delete(url, headers=company.headers)
    assert _said(nothing) == (409, "nothing_waits_to_be_published")
    first = await client.put(url, json={"at": later(hours=1)}, headers=company.headers)
    assert (first.json()["state"], first.json()["scheduled"]) == ("waiting", True)
    await client.put(url, json={"at": later(hours=5)}, headers=company.headers)
    await rewind(carousel, timedelta(hours=2))
    assert await work() == 0
    cancelled = await client.delete(url, headers=company.headers)
    assert cancelled.json()["state"] == "left_out"
    await client.put(_AUTOMATIC, json={"automatic": True}, headers=company.headers)
    await _automatic_round()
    assert not instagram.writes()
    await client.put(url, json={"at": later(hours=1)}, headers=company.headers)
    await rewind(carousel, timedelta(hours=2))
    assert await work() == 1
    assert (await state_of(client, company.headers, carousel))["state"] == "published"


# Scenario: A time that cannot be
async def test_times_that_cannot_be(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    for at, code in (
        (later(minutes=-1), "publish_time_past"),
        (later(days=31), "publish_time_too_far"),
    ):
        answer = await client.put(
            publication_url(carousel), json={"at": at}, headers=company.headers
        )
        assert _said(answer) == (422, code)
    naive = {"at": "2030-01-01T10:00:00"}
    answer = await client.put(
        publication_url(carousel), json=naive, headers=company.headers
    )
    assert answer.status_code == 422


# Scenario: Publish automatically after the approval
async def test_automatic(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    before = await finished(client, company.headers, channels)
    later_on = await finished(
        client, company.headers, channels, workflow_status="awaiting_review"
    )
    switched = await client.put(
        _AUTOMATIC, json={"automatic": True}, headers=company.headers
    )
    assert switched.json()["automatic"] is True
    await _automatic_round()
    assert not instagram.accounts[_OURS].posts

    await change_carousel(
        later_on, workflow_status=WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
    )
    await _automatic_round()
    assert (await state_of(client, company.headers, later_on))["state"] == "published"
    assert (await state_of(client, company.headers, before))["state"] == "left_out"
    await _automatic_round()
    assert len(instagram.accounts[_OURS].posts) == 1

    await change_carousel(before, workflow_status="awaiting_review")
    await _automatic_round()
    await change_carousel(before, workflow_status=WORKFLOW_STATUS_APPROVED_FOR_PUBLISH)
    await _automatic_round()
    assert (await state_of(client, company.headers, before))["state"] == "published"


# Scenario: Automatic publishing is off at first
async def test_off_at_first(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    await finished(client, company.headers, channels)
    await _automatic_round()
    assert not instagram.writes()


# Scenario: The answer of Instagram is lost
async def test_lost_answer(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    instagram.lose = 1
    await publish(client, company.headers, carousel)
    await work()
    waits = await state_of(client, company.headers, carousel)
    assert (waits["state"], waits["problem"]) == ("waiting", "instagram_not_answering")
    await change_carousel(carousel, caption="Outro texto")
    await rewind(carousel, timedelta(minutes=5))
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert seen["state"] == "published"
    assert len(instagram.accounts[_OURS].posts) == 1


# Scenario: The answer of Instagram is lost
async def test_published_but_not_found(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    """Two posts could be it, so nothing is guessed, and nothing is posted again."""
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    instagram.lose = 1
    await publish(client, company.headers, carousel)
    await work()
    account = instagram.accounts[_OURS]
    account.posts.append("by-hand")
    await rewind(carousel, timedelta(minutes=5))
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert (seen["state"], seen["problem"]) == ("failed", "perhaps_published")
    await publish(client, company.headers, carousel)
    await work()
    assert len(account.posts) == 2


# Scenario: The server stops while it publishes
@pytest.mark.parametrize("moment", ["media_publish", "media"])
async def test_server_stops(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, moment: str
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    stopped = asyncio.Event()

    async def hangs(call: Call) -> None:
        if call.method == "POST" and call.path.endswith(f"/{moment}"):
            stopped.set()
            await asyncio.sleep(60)

    instagram.after = hangs
    running = asyncio.create_task(work())
    await stopped.wait()
    asked = await publish(client, company.headers, carousel)
    assert _said(asked) == (409, "being_published")
    cancelled = await client.delete(publication_url(carousel), headers=company.headers)
    assert _said(cancelled) == (409, "being_published")
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running
    instagram.after = None
    assert await work() == 0
    await rewind(carousel, timedelta(minutes=31))
    assert await work() == 1
    seen = await state_of(client, company.headers, carousel)
    assert seen["state"] == "published"
    assert len(instagram.accounts[_OURS].posts) == 1


# Scenario: Two at once
async def test_two_at_once(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    answers = await asyncio.gather(
        publish(client, company.headers, carousel),
        publish(client, company.headers, carousel),
    )
    assert {answer.status_code for answer in answers} <= {202, 409}
    assert sum(await asyncio.gather(work(), work(), work())) == 1
    assert len(instagram.accounts[_OURS].posts) == 1


# Scenario: Instagram fails for a while
async def test_three_attempts(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    instagram.before = lambda _: graph_error(2, 500)
    for state in ("waiting", "waiting", "failed"):
        assert await work() == 1
        assert await work() == 0
        seen = await state_of(client, company.headers, carousel)
        assert (seen["state"], seen["problem"]) == (state, "instagram_not_answering")
        await rewind(carousel, timedelta(minutes=11))
    instagram.before = None
    await publish(client, company.headers, carousel)
    await work()
    assert (await state_of(client, company.headers, carousel))["state"] == "published"


# Scenario: The limit of Instagram
async def test_daily_limit(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    instagram.accounts[_OURS].left = 0
    await publish(client, company.headers, carousel)
    await work()
    seen = await state_of(client, company.headers, carousel)
    assert (seen["state"], seen["problem"]) == ("failed", "instagram_daily_limit")
    assert not instagram.writes()


# Scenario: A token that stopped working
@pytest.mark.parametrize(
    ("code", "problem"),
    [
        (190, "instagram_token_expired_or_invalid"),
        (10, "instagram_permission_missing"),
    ],
)
async def test_token_stopped(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    code: int,
    problem: str,
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    instagram.before = lambda _: graph_error(code)
    await work()
    connection = await client.get(CONNECTION, headers=company.headers)
    assert connection.json()["problem"] == problem
    seen = await state_of(client, company.headers, carousel)
    assert (seen["problem"], seen["refusal"]) == (problem, problem)


# Scenario: The pictures for Instagram
async def test_pictures_only_meanwhile(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    del client.headers["Authorization"]
    public = f"/api/carousels/{carousel}/slide-images/pt/slide_1.jpg"
    assert (await client.get(public)).status_code == 404
    await publish(client, company.headers, carousel)
    got: list[Response] = []

    async def fetches(_call: Call) -> None:
        if instagram.pictures and len(got) < len(instagram.pictures):
            address = instagram.pictures[-1]
            assert address.startswith(f"{SITE}/api/publication-pictures/")
            got.append(await client.get(address.removeprefix(SITE)))
            folder = address.removeprefix(SITE).rsplit("/", 1)[0]
            for name in ("carousel.pdf", "slide_9.jpg", "..%2Fcarousel.pdf"):
                refused = await client.get(f"{folder}/{name}")
                assert refused.status_code in {404, 422}
            await change_carousel(carousel, workflow_status="awaiting_review")
            assert (await client.get(address.removeprefix(SITE))).status_code == 404
            await change_carousel(
                carousel, workflow_status=WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
            )

    instagram.after = fetches
    await work()
    assert [one.status_code for one in got] == [200] * SLIDES
    assert got[0].headers["content-type"] == "image/jpeg"
    assert got[0].headers["cache-control"] == "no-store"
    assert (await client.get(public)).status_code == 404
    for address in instagram.pictures:
        assert (await client.get(address.removeprefix(SITE))).status_code == 404
        assert carousel not in address
    unknown = f"/api/publication-pictures/{'x' * 43}/slide_1.jpg"
    assert (await client.get(unknown)).status_code == 404


# Scenario: The token is never given back
async def test_token_in_no_log_while_publishing(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    capfd: pytest.CaptureFixture[str],
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    instagram.lose = 1
    await publish(client, company.headers, carousel)
    await work()
    answer = await client.get(publication_url(carousel), headers=company.headers)
    written = capfd.readouterr()
    for text in (answer.text, written.out, written.err, *instagram.pictures):
        assert _OURS not in text
    for call in instagram.calls:
        assert _OURS not in call.path


# Scenario: The company is paused
async def test_paused(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await client.put(_AUTOMATIC, json={"automatic": True}, headers=company.headers)
    await publish(client, company.headers, carousel)
    limits = {**LIMITS, "paused": True}
    owner = await admin_headers()
    paused = await client.put(company.made.limits(), json=limits, headers=owner)
    assert paused.status_code == 200, paused.text
    instagram.calls.clear()
    await _automatic_round()
    assert not instagram.calls
    await client.put(company.made.limits(), json=LIMITS, headers=owner)
    seen = await state_of(client, company.headers, carousel)
    assert (seen["state"], seen["problem"]) == ("failed", "company_closed")
