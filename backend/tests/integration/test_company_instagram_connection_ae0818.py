"""A company connects its own Instagram account, over HTTP.

Gherkin: tests/features/company_instagram_ae0818.feature
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest
from httpx import AsyncClient, Response

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.business_profile import COOKIE_CHOSEN_COMPANY
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.company_instagram import (
    CONNECTION,
    change_connection,
    channels,
    connect,
    connected,
    connection_row,
    database_url,
)
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.fake_instagram import (
    OWNER_ACCOUNT,
    OWNER_TOKEN,
    FakeInstagram,
    graph_error,
    instagram,
    token_of,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import no_request_limiter, studio_company

__all__ = ["channels", "companies", "database_url", "instagram"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("channels")]

_CHECK = f"{CONNECTION}/check"
_AUTOMATIC = f"{CONNECTION}/automatic"
_OURS, _OTHER = token_of("padaria"), token_of("outra")
_ACCOUNT, _SECOND = "17841111111111111", "17842222222222222"


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["detail"]


async def _seen(client: AsyncClient, headers: dict[str, str]) -> dict[str, object]:
    answer = await client.get(CONNECTION, headers=headers)
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


# Scenario: The token is checked before anything is stored
async def test_checked_first(client: AsyncClient, instagram: FakeInstagram) -> None:
    made = await studio_company(client)
    instagram.account(_OURS, _ACCOUNT, "padaria.do.ze")
    body = {"token": f"  {_OURS}\n"}
    answer = await client.post(_CHECK, json=body, headers=made.headers)
    assert answer.status_code == 200, answer.text
    assert answer.json() == {"account_id": _ACCOUNT, "account_name": "padaria.do.ze"}
    assert (await _seen(client, made.headers))["connected"] is False
    assert await connection_row(made.key) is None
    assert not instagram.writes()


# Scenario: The account is connected, replaced and disconnected
async def test_connected_replaced_and_gone(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    first = await _seen(client, company.headers)
    assert first["connected"] is True
    assert first["account_name"] == f"conta.{_ACCOUNT}"
    assert first["connected_by"]
    assert first["connected_at"]
    assert first["automatic"] is False
    assert first["problem"] is None

    await client.put(_AUTOMATIC, json={"automatic": True}, headers=company.headers)
    again = await connect(client, company.headers, _OURS, _ACCOUNT)
    assert again.json()["automatic"] is True

    colleague = signed_in(await company_user(company.key))
    instagram.account(_OTHER, _SECOND, "outra.conta")
    replaced = (await connect(client, colleague, _OTHER, _SECOND)).json()
    assert replaced["account_name"] == "outra.conta"
    assert replaced["connected_by"] == "Member"
    assert replaced["automatic"] is False

    gone = await client.delete(CONNECTION, headers=company.headers)
    assert gone.status_code == 204
    assert (await _seen(client, company.headers))["connected"] is False
    assert await connection_row(company.key) is None
    again = await client.delete(CONNECTION, headers=company.headers)
    assert _said(again) == (409, "instagram_not_connected")
    switch = await client.put(
        _AUTOMATIC, json={"automatic": True}, headers=company.headers
    )
    assert _said(switch) == (409, "instagram_not_connected")


# Scenario: Another account than the one shown
async def test_another_account(client: AsyncClient, instagram: FakeInstagram) -> None:
    made = await studio_company(client)
    instagram.account(_OURS, _ACCOUNT, "padaria")
    wrong = await connect(client, made.headers, _OURS, _SECOND)
    assert _said(wrong) == (422, "instagram_account_is_not_the_one_shown")
    missing = await client.put(CONNECTION, json={"token": _OURS}, headers=made.headers)
    assert _said(missing) == (422, "instagram_account_is_not_the_one_shown")
    assert await connection_row(made.key) is None


def _silent(_call: object) -> Response:
    raise httpx.ConnectError("no route")


_REFUSALS: list[tuple[Callable[[object], Response | None], tuple[int, str]]] = [
    (lambda _: graph_error(190), (422, "instagram_token_expired_or_invalid")),
    (lambda _: graph_error(10, 403), (422, "instagram_permission_missing")),
    (lambda _: graph_error(200, 403), (422, "instagram_permission_missing")),
    (lambda _: graph_error(100), (422, "instagram_refused")),
    (lambda _: graph_error(2, 500), (503, "instagram_not_answering")),
    (lambda _: httpx.Response(200, text="<html>"), (503, "instagram_not_answering")),
    (_silent, (503, "instagram_not_answering")),
]


# Scenario: A token that cannot be used
@pytest.mark.parametrize(("answer", "said"), _REFUSALS)
async def test_refused_tokens(
    client: AsyncClient,
    instagram: FakeInstagram,
    answer: Callable[[object], Response | None],
    said: tuple[int, str],
) -> None:
    made = await studio_company(client)
    instagram.before = answer
    checked = await client.post(_CHECK, json={"token": _OURS}, headers=made.headers)
    assert _said(checked) == said
    assert _said(await connect(client, made.headers, _OURS, _ACCOUNT)) == said
    assert await connection_row(made.key) is None


# Scenario: A token that cannot be used
async def test_permission_to_publish(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    made = await studio_company(client)
    instagram.account(_OURS, _ACCOUNT, "padaria")
    instagram.before = lambda call: (
        graph_error(10, 403) if "publishing_limit" in call.path else None
    )
    checked = await client.post(_CHECK, json={"token": _OURS}, headers=made.headers)
    assert _said(checked) == (422, "instagram_permission_missing")


# Scenario: A token that cannot be used
@pytest.mark.parametrize(
    "token", ["", "abc", "EAAG" + "x" * 80, "IGAA curta", "IGAA" + "é" * 60]
)
async def test_another_kind(
    client: AsyncClient, instagram: FakeInstagram, token: str
) -> None:
    made = await studio_company(client)
    checked = await client.post(_CHECK, json={"token": token}, headers=made.headers)
    assert _said(checked) == (422, "instagram_token_of_another_kind")
    assert not instagram.calls


# Scenario: A token that cannot be used
async def test_personal_account_and_the_owners(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    made = await studio_company(client)
    instagram.account(_OURS, _ACCOUNT, "pessoa").kind = "PERSONAL"
    checked = await client.post(_CHECK, json={"token": _OURS}, headers=made.headers)
    assert _said(checked) == (422, "instagram_account_is_personal")
    owners = await connect(client, made.headers, OWNER_TOKEN, OWNER_ACCOUNT)
    assert _said(owners) == (422, "instagram_account_of_another_studio")
    assert await connection_row(made.key) is None


# Scenario: The token is never given back
async def test_never_given_back(
    client: AsyncClient, instagram: FakeInstagram, capfd: pytest.CaptureFixture[str]
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    answers = [
        await client.get(CONNECTION, headers=company.headers),
        await client.post(_CHECK, json={"token": _OURS}, headers=company.headers),
        await connect(client, company.headers, _OURS, _SECOND),
        await client.put(CONNECTION, json={"token": _OURS}, headers=company.headers),
        await client.put(
            CONNECTION,
            json={"token": _OURS * 40, "account_id": _ACCOUNT},
            headers=company.headers,
        ),
    ]
    instagram.before = _silent
    answers.append(
        await client.post(_CHECK, json={"token": _OURS}, headers=company.headers)
    )
    row = await connection_row(company.key)
    assert row is not None
    stored = [str(getattr(row, one.name)) for one in row.__table__.columns]
    written = capfd.readouterr()
    for text in [*(one.text for one in answers), *stored, written.out, written.err]:
        assert _OURS not in text
        assert "padariaxxx" not in text


# Scenario: Who may connect
async def test_who_may_connect(client: AsyncClient, instagram: FakeInstagram) -> None:
    del instagram
    owner = await admin_headers()
    own = await client.get(CONNECTION, headers=owner)
    assert _said(own) == (409, "only_a_company_connects_a_channel")
    editor = auth_headers_for(
        await create_test_user("someone@integration.test", UserRole.EDITOR)
    )
    chosen = {"Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
    assert (
        await client.get(CONNECTION, headers={**editor, **chosen})
    ).status_code == 403
    del client.headers["Authorization"]
    for answer in (
        await client.get(CONNECTION),
        await client.post(_CHECK, json={"token": _OURS}),
        await client.put(CONNECTION, json={"token": _OURS, "account_id": _ACCOUNT}),
        await client.delete(CONNECTION),
    ):
        assert answer.status_code == 401


# Scenario: The connection of another company
async def test_only_their_own(client: AsyncClient, instagram: FakeInstagram) -> None:
    first = await connected(client, instagram, _OURS, _ACCOUNT)
    second = await studio_company(client)
    asked = {"company": first.key, "company_key": first.key}
    seen = await client.get(CONNECTION, params=asked, headers=second.headers)
    assert seen.json()["connected"] is False
    gone = await client.delete(CONNECTION, params=asked, headers=second.headers)
    assert _said(gone) == (409, "instagram_not_connected")

    instagram.account(_OTHER, _SECOND, "outra")
    body = {"token": _OTHER, "account_id": _SECOND, **asked}
    put = await client.put(CONNECTION, json=body, params=asked, headers=second.headers)
    assert put.status_code == 200
    assert (await _seen(client, first.headers))["account_name"] == f"conta.{_ACCOUNT}"
    assert (await client.delete(CONNECTION, headers=second.headers)).status_code == 204
    assert await connection_row(first.key) is not None


# Scenario: A company whose claims need a check
async def test_insurer_connects_and_cannot_switch_on(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    instagram.account(_OURS, _ACCOUNT, "corretora")
    answer = await connect(client, headers, _OURS, _ACCOUNT)
    assert answer.status_code == 200, answer.text
    assert answer.json()["refusal"] == "company_insurance_facts_missing"
    switch = await client.put(_AUTOMATIC, json={"automatic": True}, headers=headers)
    assert _said(switch) == (409, "company_insurance_facts_missing")
    off = await client.put(_AUTOMATIC, json={"automatic": False}, headers=headers)
    assert off.json()["automatic"] is False


async def test_a_server_without_a_key(
    client: AsyncClient, instagram: FakeInstagram, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = await studio_company(client)
    monkeypatch.setenv("CREDENTIALS_ENCRYPTION_KEY", "")
    get_settings.cache_clear()
    checked = await client.post(_CHECK, json={"token": _OURS}, headers=made.headers)
    assert _said(checked) == (503, "company_channels_not_available")
    assert not instagram.calls


# Scenario: A token that stopped working
async def test_an_ended_token_is_told(
    client: AsyncClient, instagram: FakeInstagram
) -> None:
    company = await connected(client, instagram, _OURS, _ACCOUNT)
    row = await connection_row(company.key)
    assert row is not None
    await change_connection(company.key, expires_at=row.connected_at)
    seen = await _seen(client, company.headers)
    assert seen["problem"] == "instagram_token_expired_or_invalid"
