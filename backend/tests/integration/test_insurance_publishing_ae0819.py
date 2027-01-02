"""An insurance company publishes only what the rules and the insurer let out.

Gherkin: tests/features/insurance_publishing_ae0819.feature
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
from pathlib import Path
from shutil import copytree

import pytest
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy import update

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CarouselSlideModel
from tests.support.company_instagram import (
    CAPTION,
    CONNECTION,
    change_carousel,
    channels,
    connect,
    connected,
    database_url,
    finished,
    later,
    publication_url,
    publish,
    rewind,
)
from tests.support.company_users import company_user, signed_in
from tests.support.fake_instagram import FakeInstagram, instagram, token_of
from tests.support.insured_studio import (
    FACTS,
    TOKEN,
    MadeWith,
    answer,
    approval_url,
    insured,
    insurer,
    made_with,
    one_round,
    record,
    seen,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import no_request_limiter, studio_company

__all__ = ["channels", "companies", "database_url", "instagram", "made_with"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("channels")]

_MISSING = "insurer_approval_missing"
_OUTDATED = "insurer_approval_outdated"
_REFUSED = "company_claims_refused"
_UNCHECKED = "company_claims_need_a_check"
_FACTS = "company_insurance_facts_missing"
_AUTOMATIC = f"{CONNECTION}/automatic"
_BANNED = "Cobertura total"


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answered: Response) -> tuple[int, str]:
    return answered.status_code, answered.json()["detail"]


async def _change_slide(carousel: str, **values: object) -> None:
    async with get_session_maker()() as session:
        await session.execute(
            update(CarouselSlideModel)
            .where(
                CarouselSlideModel.project_id == carousel,
                CarouselSlideModel.slide_number == 2,
            )
            .values(**values)
        )
        await session.commit()


# Scenario: Everything is checked and approved
async def test_goes_out_once(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    before = await seen(client, company.headers, carousel)
    assert (before["refusal"], before["insured"]["approval"]) == (_MISSING, None)
    assert before["insured"]["refused"] == []
    assert before["insured"]["approver_name"] == FACTS["approver_name"]
    kept = await record(client, company.headers, carousel)
    assert kept.status_code == 201, kept.text
    given = kept.json()["insured"]["approval"]
    assert (given["insurer"], given["approver_name"], given["approver_role"]) == (
        FACTS["insurer"],
        FACTS["approver_name"],
        FACTS["approver_role"],
    )
    assert given["current"] and given["recorded_by"]
    assert (await publish(client, company.headers, carousel)).status_code == 202
    await one_round(made_with)
    await one_round(made_with)
    posts = instagram.accounts[TOKEN].posts
    assert [instagram.captions[post] for post in posts] == [CAPTION]
    assert (await seen(client, company.headers, carousel))["state"] == "published"


# Scenario: A saved text breaks a claim rule
@pytest.mark.parametrize(
    ("values", "language"),
    [
        ({"body": f"{_BANNED} para você."}, "pt"),
        ({"extras": {"translation_en": {"body": "Full of peace, no red tape."}}}, "en"),
        ({"extras": {"look": {"label": {"pt": _BANNED, "en": "Ok"}}}}, "pt"),
        ({"extras": {"added": [{"text": _BANNED}]}}, "pt"),
    ],
)
async def test_a_slide_that_promises(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    made_with: MadeWith,
    values: dict[str, object],
    language: str,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    copytree(channels / carousel / "pt", channels / carousel / "en")
    await _change_slide(carousel, **values)
    found = await seen(client, company.headers, carousel)
    assert found["refusal"] == _REFUSED
    words = "no red tape" if language == "en" else _BANNED.lower()
    place = [
        (each["slide"], each["language"], words in each["words"].lower())
        for each in found["insured"]["refused"]
    ]
    assert (2, language, True) in place
    assert _said(await publish(client, company.headers, carousel)) == (409, _REFUSED)
    content = found["insured"]["content"]
    again = await record(client, company.headers, carousel, content)
    assert _said(again) == (409, _REFUSED)
    assert not instagram.writes()


# Scenario: A saved text breaks a claim rule
async def test_a_caption_that_promises(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await change_carousel(carousel, caption=f"{_BANNED} para todos.")
    found = await seen(client, company.headers, carousel)
    first = found["insured"]["refused"][0]
    assert found["refusal"] == _REFUSED
    assert (first["slide"], first["field"]) == (None, "caption")
    assert first["words"].lower() == _BANNED.lower()


# Scenario: No approval of the insurer
async def test_without_the_insurer(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    headers = company.headers
    assert _said(await publish(client, headers, carousel)) == (409, _MISSING)
    plan = await client.put(
        publication_url(carousel), json={"at": later(hours=1)}, headers=headers
    )
    assert _said(plan) == (409, _MISSING)
    await client.put(_AUTOMATIC, json={"automatic": True}, headers=headers)
    await one_round(made_with)
    assert not instagram.writes()


async def _a_slide(carousel: str, folder: Path) -> None:
    del folder
    await _change_slide(carousel, heading="Outro passo")


async def _a_caption(carousel: str, folder: Path) -> None:
    del folder
    await change_carousel(carousel, caption="Outra legenda")


async def _a_picture(carousel: str, folder: Path) -> None:
    Image.new("RGB", (1080, 1350), (1, 2, 3)).save(
        folder / carousel / "pt" / "slide_1.jpg"
    )


Change = Callable[[str, Path], Awaitable[None]]


# Scenario: The content changed after the approval
# Scenario: The content changes while the post waits
@pytest.mark.parametrize("change", [_a_slide, _a_caption, _a_picture])
async def test_another_content(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    made_with: MadeWith,
    change: Change,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    headers = company.headers
    await record(client, headers, carousel)
    planned = await client.put(
        publication_url(carousel), json={"at": later(hours=1)}, headers=headers
    )
    assert planned.status_code == 200, planned.text
    await change(carousel, channels)
    found = await seen(client, headers, carousel)
    assert found["refusal"] == _OUTDATED
    assert not found["insured"]["approval"]["current"]
    await rewind(carousel, timedelta(hours=2))
    await one_round(made_with)
    after = await seen(client, headers, carousel)
    assert (after["state"], after["problem"]) == ("failed", _OUTDATED)
    assert not instagram.writes()
    await record(client, headers, carousel)
    assert (await publish(client, headers, carousel)).status_code == 202


# Scenario: The content changed after the approval
async def test_another_fact_of_the_company(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    other = {**FACTS, "approver_name": "Outra Pessoa"}
    await answer(client, company.headers, insurance=other)
    found = await seen(client, company.headers, carousel)
    assert found["refusal"] == _OUTDATED


# Scenario: The approval is for what the page showed
async def test_an_old_page(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    shown = (await seen(client, company.headers, carousel))["insured"]["content"]
    await change_carousel(carousel, caption="Outra legenda")
    late = await record(client, company.headers, carousel, shown)
    assert _said(late) == (409, "insurer_approval_of_other_content")
    future = await client.post(
        approval_url(carousel),
        json={"content": shown, "approved_on": later(days=3)[:10]},
        headers=company.headers,
    )
    assert _said(future) == (422, "insurer_approval_date_in_future")


# Scenario: The approval is taken back
async def test_taken_back(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    headers = company.headers
    await record(client, headers, carousel)
    await record(client, headers, carousel)
    await publish(client, headers, carousel)
    gone = await client.delete(approval_url(carousel), headers=headers)
    assert gone.status_code == 200, gone.text
    assert gone.json()["insured"]["approval"] is None
    await one_round(made_with)
    after = await seen(client, headers, carousel)
    assert (after["state"], after["problem"]) == ("failed", _MISSING)
    assert not instagram.writes()
    again = await client.delete(approval_url(carousel), headers=headers)
    assert _said(again) == (409, _MISSING)


# Scenario: The claims cannot be checked
@pytest.mark.parametrize("how", ["gone", "without a brief", "broken"])
async def test_no_check_no_post(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    made_with: MadeWith,
    how: str,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    await publish(client, company.headers, carousel)
    made_with.state = {"brief": None} if how == "without a brief" else None
    made_with.broken = how == "broken"
    assert (await seen(client, company.headers, carousel))["refusal"] == _UNCHECKED
    await one_round(made_with)
    after = await seen(client, company.headers, carousel)
    assert (after["state"], after["problem"]) == ("failed", _UNCHECKED)
    assert not instagram.writes()


# Scenario: The claims cannot be checked
async def test_a_server_without_the_workflows(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    assert _said(await publish(client, company.headers, carousel)) == (409, _UNCHECKED)


# Scenario: Facts of the company are missing
@pytest.mark.parametrize(
    "fact", ["registration", "insurer", "approver_name", "approver_role"]
)
async def test_a_missing_fact(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    made_with: MadeWith,
    fact: str,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await answer(client, company.headers, insurance={**FACTS, fact: None})
    found = await seen(client, company.headers, carousel)
    assert (found["refusal"], found["missing"]) == (_FACTS, [fact])
    assert _said(await publish(client, company.headers, carousel)) == (409, _FACTS)
    shown = (await client.get(CONNECTION, headers=company.headers)).json()
    assert (shown["refusal"], shown["missing"]) == (_FACTS, [fact])
    refused = await record(client, company.headers, carousel, "x")
    assert _said(refused) == (409, _FACTS)


# Scenario: A listed insurer
async def test_a_listed_insurer(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    instagram.account(TOKEN, "1", "corretora")
    await connect(client, headers, TOKEN, "1")
    carousel = await finished(client, headers, channels)
    found = await seen(client, headers, carousel)
    assert found["refusal"] == _FACTS
    assert {"registration", "standard_texts"} <= set(found["missing"])
    assert _said(await publish(client, headers, carousel)) == (409, _FACTS)


# Scenario: The approval of another company
async def test_another_company(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    other = (await studio_company(client)).headers
    url = approval_url(carousel)
    body = {"content": "x", "approved_on": "2026-12-30"}
    tried = [
        await client.get(publication_url(carousel), headers=other),
        await client.post(url, json=body, headers=other),
        await client.delete(url, headers=other),
    ]
    assert [each.status_code for each in tried] == [404, 404, 404]
    assert (await seen(client, company.headers, carousel))["insured"]["approval"]


# Scenario: No approval of the insurer
async def test_a_company_without_claims_needs_none(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company = await connected(client, instagram, token_of("padaria"), "2")
    carousel = await finished(client, company.headers, channels)
    assert (await seen(client, company.headers, carousel))["insured"] is None
    needless = await record(client, company.headers, carousel, "x")
    assert _said(needless) == (409, "insurer_approval_not_needed")


# Scenario: Automatic publishing waits for the insurer
async def test_automatic(
    client: AsyncClient, instagram: FakeInstagram, channels: Path, made_with: MadeWith
) -> None:
    company = await insurer(client, instagram)
    headers = company.headers
    carousel = await finished(client, headers, channels, workflow_status="draft")
    await client.put(_AUTOMATIC, json={"automatic": True}, headers=headers)
    await change_carousel(carousel, workflow_status="approved_for_publish")
    await one_round(made_with)
    assert not instagram.writes()
    assert (await seen(client, headers, carousel))["state"] is None
    await record(client, headers, carousel)
    await one_round(made_with)
    assert len(instagram.accounts[TOKEN].posts) == 1
