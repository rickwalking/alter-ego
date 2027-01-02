"""Who may not publish whatever they connected, renewals, and the owner beside them.

Gherkin: tests/features/company_instagram_ae0818.feature
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from rag_backend.bootstrap.company_channels import (
    company_channels_running,
    company_channels_work,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot import prepare_instagram_credentials
from rag_backend.modules.business_profile import BusinessProfile
from rag_backend.modules.company_channels import channel_steps, run_round
from rag_backend.modules.company_channels.infrastructure.vault import Slot, vault_of
from rag_backend.modules.company_channels.renewals import CompanyRenewals
from rag_backend.modules.studio_companies import companies as studio
from tests.support.company_instagram import (
    CONNECTION,
    change_carousel,
    change_connection,
    channels,
    connect,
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
from tests.support.company_users import company_user, signed_in
from tests.support.fake_instagram import (
    OWNER_TOKEN,
    Call,
    FakeInstagram,
    graph_error,
    instagram,
    token_of,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import no_request_limiter

__all__ = ["channels", "companies", "database_url", "instagram"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("channels")]

_OURS, _OTHER = token_of("padaria"), token_of("outra")
_YOUNGER = token_of("nova")
_ACCOUNT, _SECOND = "17841111111111111", "17842222222222222"
_AUTOMATIC = f"{CONNECTION}/automatic"
_CLAIMS = "company_insurance_facts_missing"
_MADE_BEFORE = "carousel_made_before_publishing"

Edit = Callable[[BusinessProfile], BusinessProfile]


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["detail"]


def _checked(profile: BusinessProfile) -> BusinessProfile:
    gates = profile.gates.model_copy(update={"compliance": "life_insurance/v1"})
    return profile.model_copy(update={"gates": gates})


def _with_footer(profile: BusinessProfile) -> BusinessProfile:
    footer = {"pt": "Consulte a apólice.", "en": "See the policy."}
    gates = type(profile.gates).model_validate({
        **profile.gates.model_dump(),
        "footer_disclaimer": footer,
    })
    return profile.model_copy(update={"gates": gates})


def _brokered(profile: BusinessProfile) -> BusinessProfile:
    identity = profile.identity.model_copy(update={"broker_registration": "SUSEP 1"})
    return profile.model_copy(update={"identity": identity})


def _made_before(profile: BusinessProfile) -> BusinessProfile:
    off = profile.publication.model_copy(update={"enabled": False})
    return profile.model_copy(update={"publication": off})


def _studio_makes(monkeypatch: pytest.MonkeyPatch, edit: Edit) -> None:
    """Every company of the studio has the profile ``edit`` makes of its own."""
    original = studio.studio_profile
    monkeypatch.setattr(
        studio, "studio_profile", lambda key, answers: edit(original(key, answers))
    )


async def _all_refused(
    client: AsyncClient, headers: dict[str, str], carousel: str
) -> None:
    url = publication_url(carousel)
    assert (await state_of(client, headers, carousel))["refusal"] == _CLAIMS
    assert _said(await publish(client, headers, carousel)) == (409, _CLAIMS)
    plan = await client.put(url, json={"at": later(hours=1)}, headers=headers)
    assert _said(plan) == (409, _CLAIMS)
    switch = await client.put(_AUTOMATIC, json={"automatic": True}, headers=headers)
    assert _said(switch) == (409, _CLAIMS)


# Scenario: A company whose claims need a check
async def test_a_listed_insurer(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    instagram.account(_OURS, _ACCOUNT, "corretora")
    assert (await connect(client, headers, _OURS, _ACCOUNT)).status_code == 200
    carousel = await finished(client, headers, channels)
    await _all_refused(client, headers, carousel)
    assert not instagram.writes()


# Scenario: A company whose claims need a check
@pytest.mark.parametrize("edit", [_checked, _with_footer, _brokered])
async def test_an_insurer_made_in_the_studio(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    monkeypatch: pytest.MonkeyPatch,
    edit: Edit,
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    free = await finished(client, company.headers, channels)
    await publish(client, company.headers, free)
    with monkeypatch.context() as patched:
        _studio_makes(patched, edit)
        await _all_refused(client, company.headers, free)
        await work()
        seen = await state_of(client, company.headers, free)
        assert (seen["state"], seen["problem"]) == ("failed", _CLAIMS)
        ruled = await finished(client, company.headers, channels)
    kept = await publish(client, company.headers, ruled)
    assert _said(kept) == (409, _CLAIMS)
    assert not instagram.writes()


# Scenario: A carousel made before publishing was possible
async def test_made_before(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    with monkeypatch.context() as patched:
        _studio_makes(patched, _made_before)
        old = await finished(
            client, company.headers, channels, workflow_status="awaiting_review"
        )
    await client.put(_AUTOMATIC, json={"automatic": True}, headers=company.headers)
    await change_carousel(old, workflow_status="approved_for_publish")
    await run_round(channel_steps(get_session_maker(), get_settings()))
    seen = await state_of(client, company.headers, old)
    assert (seen["state"], seen["refusal"]) == ("left_out", _MADE_BEFORE)
    answer = await publish(client, company.headers, old)
    assert _said(answer) == (409, _MADE_BEFORE)
    assert not instagram.writes()


async def _renew() -> None:
    await CompanyRenewals.over_http(get_session_maker(), get_settings()).run()


def _ago(**by: float) -> datetime:
    return datetime.now(UTC) - timedelta(**by)


async def _token_of(company: str) -> str | None:
    row = await connection_row(company)
    assert row is not None
    slot = Slot(company, "instagram")
    return vault_of(get_settings()).open(slot, row.sealed_token)


# Scenario: A token is renewed in time
async def test_one_failure_does_not_stop_the_other(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    first = await connected(client, instagram, _OURS, _ACCOUNT)
    second = await connected(client, instagram, _OTHER, _SECOND)
    instagram.calls.clear()
    await _renew()
    assert not instagram.calls
    for company in (first, second):
        await change_connection(company.key, connected_at=_ago(days=3))
    instagram.renewed[_OTHER] = _YOUNGER
    instagram.before = lambda call: graph_error(2, 500) if call.token == _OURS else None
    await _renew()
    told = (await client.get(CONNECTION, headers=first.headers)).json()
    assert told["renewal_problem"] == "instagram_not_answering"
    assert told["problem"] is None
    fine = (await client.get(CONNECTION, headers=second.headers)).json()
    assert fine["renewal_problem"] is None
    assert await _token_of(second.key) == _YOUNGER

    instagram.before = None
    instagram.calls.clear()
    await _renew()
    assert not instagram.calls
    await change_connection(first.key, renewal_tried_at=_ago(days=1))
    await _renew()
    told = (await client.get(CONNECTION, headers=first.headers)).json()
    assert told["renewal_problem"] is None
    assert OWNER_TOKEN not in instagram.tokens()


# Scenario: A token that stopped working
async def test_a_refused_renewal(client: AsyncClient, instagram: FakeInstagram) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    await change_connection(company.key, connected_at=_ago(days=3))
    instagram.before = lambda _: graph_error(190)
    await _renew()
    told = (await client.get(CONNECTION, headers=company.headers)).json()
    assert told["problem"] == "instagram_token_expired_or_invalid"
    other = await connected_with_another_key(company.key)
    instagram.calls.clear()
    await _renew()
    assert other == "instagram_token_expired_or_invalid"
    assert not instagram.calls


async def connected_with_another_key(company: str) -> str | None:
    """A sealed text the key of the server does not open, when it is due."""
    await change_connection(
        company, problem=None, sealed_token="another", renewal_tried_at=None
    )
    await _renew()
    row = await connection_row(company)
    return None if row is None else row.problem


# Scenario: A renewal that comes too late
async def test_a_late_renewal(client: AsyncClient, instagram: FakeInstagram) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    await change_connection(company.key, connected_at=_ago(days=3))
    instagram.account(_OTHER, _SECOND, "outra")
    instagram.renewed[_OURS] = _YOUNGER

    async def replaces(call: Call) -> None:
        if call.path.endswith("refresh_access_token"):
            instagram.after = None
            await connect(client, company.headers, _OTHER, _SECOND)

    instagram.after = replaces
    await _renew()
    assert await _token_of(company.key) == _OTHER


# Scenario: The owner's publishing
async def test_the_owner_beside_them(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    await prepare_instagram_credentials(get_settings())
    before = await _owners_rows()
    assert before[0] != "[]"
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    await run_round(channel_steps(get_session_maker(), get_settings()))
    assert len(instagram.accounts[_OURS].posts) == 1
    await change_connection(company.key, connected_at=_ago(days=3))
    await _renew()
    assert await _owners_rows() == before
    assert OWNER_TOKEN not in instagram.tokens()
    assert not instagram.accounts[OWNER_TOKEN].posts
    owners = await client.post(
        f"/api/carousels/{carousel}/publish/instagram", json={}, headers=company.headers
    )
    assert _said(owners) == (409, "profile_publication_not_allowed")
    assert len(instagram.accounts[_OURS].posts) == 1


async def _owners_rows() -> tuple[str, str]:
    """The owner's sealed token and the posts in the owner's numbers."""
    async with get_session_maker()() as session:
        token = await session.execute(text("SELECT * FROM integration_credentials"))
        posts = await session.execute(text("SELECT * FROM instagram_manual_publishes"))
        return str(token.all()), str(posts.all())


async def test_a_round_goes_on_after_a_failure() -> None:
    done: list[str] = []

    async def breaks() -> None:
        raise RuntimeError

    async def works() -> None:
        done.append("worked")

    steps: tuple[Callable[[], Awaitable[object]], ...] = (breaks, works)
    await run_round(steps)
    assert done == ["worked"]


async def test_the_loop_runs_only_where_it_can(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    async with company_channels_running(get_settings()):
        for _ in range(200):
            if (await state_of(client, company.headers, carousel))["permalink"]:
                break
    assert (await state_of(client, company.headers, carousel))["state"] == "published"
    monkeypatch.setenv("CREDENTIALS_ENCRYPTION_KEY", "")
    get_settings.cache_clear()
    assert not company_channels_work(get_settings())
    async with company_channels_running(get_settings()):
        pass


# Scenario: The server stops while it publishes
async def test_a_changed_text_gets_another_container(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    """The one that was prepared before and never posted is left behind."""
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    carousel = await finished(client, company.headers, channels)
    await publish(client, company.headers, carousel)
    instagram.before = lambda call: (
        graph_error(2, 500) if call.path.endswith("media_publish") else None
    )
    await work()
    instagram.before = None
    await change_carousel(carousel, caption="Texto novo")
    await rewind(carousel, timedelta(minutes=5))
    await work()
    posts = instagram.accounts[_OURS].posts
    assert [instagram.captions[post] for post in posts] == ["Texto novo"]
