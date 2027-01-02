"""The studio asks whether it sells insurance, and what follows from the answer.

Gherkin: tests/features/insurance_publishing_ae0819.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient, Response

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import StudioCompanyModel
from tests.support.company_instagram import (
    CONNECTION,
    change_carousel,
    channels,
    connected,
    database_url,
    finished,
    publish,
)
from tests.support.fake_instagram import FakeInstagram, instagram
from tests.support.insured_studio import (
    ACCOUNT,
    ANSWERS_URL,
    FACTS,
    TOKEN,
    MadeWith,
    answer,
    made_with,
    one_round,
    record,
    seen,
)
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import (
    ANSWERS,
    accepted,
    invited,
    new_email,
    no_request_limiter,
)

__all__ = ["channels", "companies", "database_url", "instagram", "made_with"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("channels")]

_AGAIN = "company_insurance_ask_again"
_UNANSWERED = "company_insurance_unanswered"
_WITHOUT_RULES = "carousel_made_without_insurance_rules"
_NO: dict[str, object] = {"sells": False}
_NO_AGAIN: dict[str, object] = {"sells": False, "asked_again": True}
_BROKER = "Corretora de seguros de vida no interior"


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answered: Response) -> tuple[int, str]:
    return answered.status_code, answered.json()["detail"]


async def _never_asked(company: str) -> None:
    """As a studio from before the question is stored."""
    async with get_session_maker()() as session:
        row = await session.get(StudioCompanyModel, company)
        assert row is not None
        row.answers = {
            key: value for key, value in row.answers.items() if key != "insurance"
        }
        await session.commit()


# Scenario: A no that does not fit
async def test_the_link_stays_unused(client: AsyncClient) -> None:
    link = await invited(client, new_email())
    first = await accepted(client, link["token"], about=_BROKER, insurance=_NO)
    assert _said(first) == (422, _AGAIN)
    second = await accepted(client, link["token"], about=_BROKER, insurance=_NO_AGAIN)
    assert second.status_code == 201, second.text


# Scenario: A no that does not fit
async def test_changed_later(client: AsyncClient, instagram: FakeInstagram) -> None:
    company = await connected(client, instagram, TOKEN, ACCOUNT)
    refused = await answer(client, company.headers, about=_BROKER)
    assert _said(refused) == (422, _AGAIN)
    stored = (await client.get(ANSWERS_URL, headers=company.headers)).json()
    assert stored == ANSWERS
    kept = await answer(client, company.headers, about=_BROKER, insurance=_NO_AGAIN)
    assert kept.status_code == 200, kept.text


# Scenario: A carousel that speaks of selling insurance
async def test_a_carousel_that_sells(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, TOKEN, ACCOUNT)
    headers = company.headers
    carousel = await finished(client, headers, channels)
    await change_carousel(carousel, topic="Como contratar um seguro de vida")
    assert _said(await publish(client, headers, carousel)) == (409, _AGAIN)
    await answer(client, headers, insurance=_NO_AGAIN)
    assert (await publish(client, headers, carousel)).status_code == 202


# Scenario: A studio that was never asked
async def test_never_asked(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company = await connected(client, instagram, TOKEN, ACCOUNT)
    headers = company.headers
    carousel = await finished(client, headers, channels)
    assert (await publish(client, headers, carousel)).status_code == 202
    await _never_asked(company.key)
    shown = (await client.get(CONNECTION, headers=headers)).json()
    assert shown["refusal"] == _UNANSWERED
    answers = (await client.get(ANSWERS_URL, headers=headers)).json()
    assert answers["insurance"] is None
    await one_round(made_with)
    after = await seen(client, headers, carousel)
    assert (after["state"], after["problem"]) == ("failed", _UNANSWERED)
    assert not instagram.writes()
    await answer(client, headers, insurance=_NO)
    assert (await publish(client, headers, carousel)).status_code == 202


# Scenario: The answer changes
async def test_says_later_that_it_sells(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company = await connected(client, instagram, TOKEN, ACCOUNT)
    headers = company.headers
    old = await finished(client, headers, channels)
    saved = await answer(client, headers, insurance=FACTS)
    assert saved.status_code == 200, saved.text
    assert _said(await publish(client, headers, old)) == (409, _WITHOUT_RULES)
    new = await finished(client, headers, channels)
    await record(client, headers, new)
    assert (await publish(client, headers, new)).status_code == 202
