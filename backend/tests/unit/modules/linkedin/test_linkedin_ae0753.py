"""The text, the rules and the calls of LinkedIn.

Gherkin: tests/features/linkedin_ae0753.feature
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.linkedin import linkedin_setup, linkedin_tick
from rag_backend.modules.linkedin.constants import PostLanguage, PostState, Problem
from rag_backend.modules.linkedin.domain.little_text import little_text
from rag_backend.modules.linkedin.domain.models import (
    AnswerLostError,
    Ask,
    Connection,
    Grant,
    LinkedInProblemError,
    Material,
    Member,
    PostKey,
    checked_text,
    checked_time,
)
from rag_backend.modules.linkedin.infrastructure.channel import HttpChannel
from rag_backend.modules.linkedin.infrastructure.rows import UtcClock
from rag_backend.modules.linkedin.infrastructure.sign_in import (
    HttpSignIn,
    LinkedInApp,
)
from tests.support.fake_linkedin import (
    DOCUMENT,
    POST,
    TOKEN,
    FakeLinkedIn,
    losing,
    refusing,
)

_NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
_KEY = PostKey("p", PostLanguage.PT)
_MATERIAL = Material("Oi (mundo) #IA", "Título", b"%PDF")


def _connection(ends_at: datetime = _NOW + timedelta(days=60)) -> Connection:
    return Connection(
        company_key="pedro",
        member=Member("m1", "Ana"),
        ends_at=ends_at,
        token=TOKEN,
    )


# Scenario: The text arrives as it was written
@pytest.mark.parametrize(
    ("written", "sent"),
    [
        ("Olá, mundo!", "Olá, mundo!"),
        ("a (b) [c] {d} <e>", r"a \(b\) \[c\] \{d\} \<e\>"),
        (r"* _x_ ~ | \ @ana", r"\* \_x\_ \~ \| \\ \@ana"),
        ("veja #IA e #ação.", r"veja {hashtag|\#|IA} e {hashtag|\#|ação}."),
        ("#meu_tema", r"{hashtag|\#|meu\_tema}"),
        ("o #1 em C# e a#b", r"o \#1 em C\# e a\#b"),
        ("https://x.com/a_b#c", r"https://x.com/a\_b\#c"),
        ("https://x.com/#c", r"https://x.com/\#c"),
        ("", ""),
    ],
)
def test_reserved_characters_are_escaped_and_hashtags_stay(
    written: str, sent: str
) -> None:
    assert little_text(written) == sent


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (None, Problem.TEXT_MISSING),
        (" \n", Problem.TEXT_MISSING),
        ("a" * 3001, Problem.TEXT_TOO_LONG),
    ],
)
def test_a_text_that_cannot_be_posted(text: str | None, problem: Problem) -> None:
    with pytest.raises(LinkedInProblemError) as refused:
        checked_text(text)
    assert refused.value.problem is problem
    assert checked_text("a" * 3000) == "a" * 3000


# Scenario: A time that does not work
@pytest.mark.parametrize(
    ("at", "problem"),
    [
        (_NOW, Problem.TIME_PAST),
        (_NOW + timedelta(days=30, seconds=1), Problem.TIME_TOO_FAR),
        (
            _NOW + timedelta(days=9, hours=23, minutes=45),
            Problem.CONNECTION_ENDS_BEFORE,
        ),
    ],
)
def test_a_time_that_does_not_work(at: datetime, problem: Problem) -> None:
    ask = Ask(key=_KEY, company_key="pedro", user_id="u", at=at)
    with pytest.raises(LinkedInProblemError) as refused:
        checked_time(ask, _connection(_NOW + timedelta(days=10)), _NOW)
    assert refused.value.problem is problem


def test_now_and_the_last_day_work() -> None:
    now = Ask(key=_KEY, company_key="pedro", user_id="u")
    last = Ask(key=_KEY, company_key="pedro", user_id="u", at=_NOW + timedelta(days=30))
    assert checked_time(now, _connection(), _NOW) == _NOW
    assert checked_time(last, _connection(), _NOW) == last.at


def test_when_a_connection_works_and_ends_soon() -> None:
    connection = _connection(_NOW + timedelta(days=10))
    assert connection.ends_soon(_NOW)
    assert not connection.ends_soon(_NOW - timedelta(seconds=1))
    assert connection.works(connection.ends_at - timedelta(seconds=1))
    assert not connection.works(connection.ends_at)


def test_only_a_person_who_looked_may_repeat_a_lost_post() -> None:
    again = {PostState.SCHEDULED, PostState.FAILED}
    ask = Ask(key=_KEY, company_key="pedro", user_id="u")
    looked = Ask(key=_KEY, company_key="pedro", user_id="u", looked=True)
    assert ask.replaces == again
    assert looked.replaces == again | {PostState.UNKNOWN}


def test_no_text_of_an_object_shows_the_token() -> None:
    grant = Grant(TOKEN, _NOW, frozenset())
    app = LinkedInApp("id", "app-secret", "https://x")
    assert TOKEN not in f"{_connection()!r}{grant!r}"
    assert "app-secret" not in repr(app)


async def _upload(linkedin: FakeLinkedIn) -> tuple[str, list[float]]:
    pauses: list[float] = []

    async def pause(seconds: float) -> None:
        pauses.append(seconds)

    async with linkedin.client() as client:
        document = await HttpChannel(client, pause).upload(_connection(), _MATERIAL)
    return document, pauses


# Scenario: Publish now
async def test_the_document_is_handed_over_and_waited_for() -> None:
    linkedin = FakeLinkedIn(statuses=["WAITING_UPLOAD", "PROCESSING", "AVAILABLE"])
    assert await _upload(linkedin) == (DOCUMENT, [3.0, 3.0])
    assert linkedin.files == [b"%PDF"]
    start = linkedin.requests[0]
    assert start.url.params["action"] == "initializeUpload"
    assert start.headers["Linkedin-Version"] == "202611"
    assert start.headers["X-Restli-Protocol-Version"] == "2.0.0"
    assert b"urn:li:person:m1" in start.content
    assert linkedin.requests[-1].url.raw_path.endswith(b"urn%3Ali%3Adocument%3AD1")


@pytest.mark.parametrize("status", ["PROCESSING_FAILED", "PROCESSING"])
async def test_a_document_linkedin_cannot_use(status: str) -> None:
    linkedin = FakeLinkedIn(statuses=[status])
    with pytest.raises(LinkedInProblemError) as refused:
        await _upload(linkedin)
    assert refused.value.problem is Problem.DOCUMENT_FAILED


@pytest.mark.parametrize(
    "address",
    [
        "http://www.linkedin.com/up",
        "https://linkedin.com.evil.test/up",
        "https://evillinkedin.com/up",
        "nothing",
    ],
)
async def test_the_token_goes_to_linkedin_only(address: str) -> None:
    linkedin = FakeLinkedIn(upload_at=address)
    with pytest.raises(LinkedInProblemError) as refused:
        await _upload(linkedin)
    assert refused.value.problem is Problem.REFUSED
    assert linkedin.files == []


# Scenario: LinkedIn refuses
@pytest.mark.parametrize(
    ("status", "problem"),
    [
        (400, Problem.REFUSED),
        (401, Problem.CONNECTION_ENDED),
        (403, Problem.PERMISSION_MISSING),
        (429, Problem.TOO_MANY),
        (500, Problem.UNREACHABLE),
    ],
)
async def test_a_refused_upload_says_why(status: int, problem: Problem) -> None:
    linkedin = FakeLinkedIn(on_start=refusing(status))
    with pytest.raises(LinkedInProblemError) as refused:
        await _upload(linkedin)
    assert refused.value.problem is problem


async def test_an_upload_nobody_answers_posted_nothing() -> None:
    linkedin = FakeLinkedIn(on_start=losing(httpx.ReadTimeout))
    with pytest.raises(LinkedInProblemError) as refused:
        await _upload(linkedin)
    assert refused.value.problem is Problem.UNREACHABLE


async def test_an_answer_nobody_can_read_counts_as_none() -> None:
    linkedin = FakeLinkedIn(on_start=lambda _r: httpx.Response(200, text="<html>"))
    with pytest.raises(LinkedInProblemError) as refused:
        await _upload(linkedin)
    assert refused.value.problem is Problem.UNREACHABLE


async def _post(linkedin: FakeLinkedIn) -> str:
    async with linkedin.client() as client:
        return await HttpChannel(client).post(_connection(), _MATERIAL, DOCUMENT)


async def test_the_post_names_the_person_the_text_and_the_document() -> None:
    linkedin = FakeLinkedIn()
    assert await _post(linkedin) == POST
    (sent,) = linkedin.posts
    assert sent["author"] == "urn:li:person:m1"
    assert sent["commentary"] == r"Oi \(mundo\) {hashtag|\#|IA}"
    assert sent["content"] == {"media": {"title": "Título", "id": DOCUMENT}}
    assert (sent["visibility"], sent["lifecycleState"]) == ("PUBLIC", "PUBLISHED")


@pytest.mark.parametrize("address", [None, "https://evil.test", "urn:li:share:x"])
async def test_a_post_without_a_usable_address_is_still_published(
    address: str | None,
) -> None:
    headers = {"x-restli-id": address} if address else {}
    linkedin = FakeLinkedIn(on_post=lambda _r: httpx.Response(201, headers=headers))
    assert await _post(linkedin) == ""


# Scenario: The answer got lost
@pytest.mark.parametrize(
    "answer",
    [losing(httpx.ReadTimeout), losing(httpx.RemoteProtocolError), refusing(503)],
)
async def test_after_the_order_to_post_a_lost_answer_is_not_a_failure(
    answer: object,
) -> None:
    with pytest.raises(AnswerLostError):
        await _post(FakeLinkedIn(on_post=answer))


async def test_a_line_that_never_opened_posted_nothing() -> None:
    with pytest.raises(LinkedInProblemError) as refused:
        await _post(FakeLinkedIn(on_post=losing(httpx.ConnectError)))
    assert refused.value.problem is Problem.UNREACHABLE


def _sign_in(client: httpx.AsyncClient) -> HttpSignIn:
    app = LinkedInApp("id", "app-secret", "https://x.test/connect/linkedin")
    return HttpSignIn(app, client, UtcClock())


# Scenario: A profile is connected
async def test_the_address_asks_for_posting_and_the_name() -> None:
    async with FakeLinkedIn().client() as client:
        address = httpx.URL(_sign_in(client).address("s t"))
    assert (address.host, address.path) == (
        "www.linkedin.com",
        "/oauth/v2/authorization",
    )
    assert dict(address.params) == {
        "response_type": "code",
        "client_id": "id",
        "redirect_uri": "https://x.test/connect/linkedin",
        "state": "s t",
        "scope": "openid profile w_member_social",
    }


@pytest.mark.parametrize("scope", ["openid,w_member_social", "openid w_member_social"])
async def test_the_code_becomes_a_token(scope: str) -> None:
    linkedin = FakeLinkedIn(scope=scope, expires_in=60)
    before = datetime.now(UTC)
    async with linkedin.client() as client:
        grant = await _sign_in(client).grant("the-code")
        member = await _sign_in(client).member(grant)
    assert (grant.token, member) == (TOKEN, Member("m1", "Ana Souza"))
    assert grant.scopes == {"openid", "w_member_social"}
    assert before + timedelta(seconds=60) <= grant.ends_at
    assert "app-secret" not in str(linkedin.requests[0].url)
    assert linkedin.requests[1].headers["Authorization"] == f"Bearer {TOKEN}"


@pytest.mark.parametrize(
    ("answer", "problem"),
    [
        (refusing(400), Problem.REFUSED),
        (refusing(401), Problem.REFUSED),
        (refusing(500), Problem.UNREACHABLE),
        (losing(httpx.ConnectError), Problem.UNREACHABLE),
    ],
)
async def test_a_code_linkedin_does_not_take(answer: object, problem: Problem) -> None:
    transport = httpx.MockTransport(answer)
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(LinkedInProblemError) as refused:
            await _sign_in(client).grant("old")
        assert refused.value.problem is problem
        grant = Grant(TOKEN, _NOW, frozenset())
        with pytest.raises(LinkedInProblemError):
            await _sign_in(client).member(grant)


# Scenario: LinkedIn is not set up
@pytest.mark.parametrize(
    "missing",
    [
        "linkedin_client_id",
        "linkedin_client_secret",
        "credentials_encryption_key",
        "carousel_public_base_url",
    ],
)
def test_every_setting_is_needed(linkedin_settings: Settings, missing: str) -> None:
    empty = type(getattr(linkedin_settings, missing))("")
    without = linkedin_settings.model_copy(update={missing: empty})
    assert linkedin_setup(without) is None
    assert linkedin_tick(without) is None


def test_the_person_returns_to_the_public_address(linkedin_settings: Settings) -> None:
    setup = linkedin_setup(linkedin_settings)
    assert setup is not None
    assert setup.app.return_address == "https://studio.test/connect/linkedin"
    assert linkedin_tick(linkedin_settings) is not None
