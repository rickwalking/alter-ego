"""The file that shows the insurer's approval: what is taken, who opens it, and no post
without it.

Gherkin: tests/features/insurance_publishing_ae0819.feature
"""

from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import pytest
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy import select, update

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import InsurerApprovalModel
from tests.support.company_instagram import (
    change_carousel,
    channels,
    database_url,
    publish,
)
from tests.support.fake_instagram import FakeInstagram, instagram
from tests.support.insured_studio import (
    PROOF,
    Given,
    MadeWith,
    approval_url,
    insured,
    made_with,
    one_round,
    record,
    seen,
)
from tests.support.slide_editor_pages import companies
from tests.support.studio_company import no_request_limiter, studio_company

__all__ = ["channels", "companies", "database_url", "instagram", "made_with"]

pytestmark = [
    pytest.mark.integration,
    pytest.mark.usefixtures("channels", "made_with"),
]

_GONE = "insurer_proof_unreadable"
_KIND = "insurer_proof_of_another_kind"
_MOST = 5 * 1024 * 1024


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    no_request_limiter(monkeypatch)


def _said(answered: Response) -> tuple[int, str]:
    return answered.status_code, answered.json()["detail"]


def _picture(kind: str) -> bytes:
    made = BytesIO()
    Image.effect_noise((300, 400), 90).save(made, kind)
    return made.getvalue()


async def _rows() -> list[InsurerApprovalModel]:
    async with get_session_maker()() as session:
        rows = await session.scalars(select(InsurerApprovalModel))
        return list(rows.all())


async def _download(
    client: AsyncClient, headers: dict[str, str], carousel: str
) -> Response:
    """Open the proof of the newest approval."""
    newest = (await _rows())[-1].id
    url = f"{approval_url(carousel)}/{newest}/proof"
    return await client.get(url, headers=headers)


# Scenario: The proof of the approval
# Scenario: Open the proof
@pytest.mark.parametrize(
    ("raw", "kind", "ending"),
    [
        (PROOF, "application/pdf", "pdf"),
        (_picture("PNG"), "image/png", "png"),
        (_picture("JPEG"), "image/jpeg", "jpg"),
    ],
)
async def test_kept_as_it_came(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    raw: bytes,
    kind: str,
    ending: str,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    sent = Given(proof=('C:\\casa\\Aprovação "final"\r\n.html', raw))
    kept = await record(client, company.headers, carousel, sent)
    assert kept.status_code == 201, kept.text
    shown = kept.json()["insured"]["approval"]
    name = f"Aprovação final.{ending}"
    assert shown["proof"] == {"name": name, "size": len(raw)}
    [row] = await _rows()
    assert row.proof_sha256 == hashlib.sha256(raw).hexdigest()
    url = f"{approval_url(carousel)}/{shown['id']}/proof"
    opened = await client.get(url, headers=company.headers)
    assert (opened.status_code, opened.content) == (200, raw)
    assert opened.headers["content-type"] == kind
    assert opened.headers["content-disposition"].startswith("attachment;")
    assert "no-store" in opened.headers["cache-control"]
    assert opened.headers["x-content-type-options"] == "nosniff"


# Scenario: No proof, or a file that is none
@pytest.mark.parametrize(
    ("proof", "refusal"),
    [
        (None, (422, "insurer_proof_missing")),
        (("a.pdf", b""), (422, "insurer_proof_missing")),
        (("a.pdf", b"<html><script>1</script></html>"), (415, _KIND)),
        (("a.pdf", b"%PDF-1.7 cut"), (415, _KIND)),
        (("a.png", _picture("PNG")[:5000]), (415, _KIND)),
        (("a.jpg", _picture("JPEG")[:5000]), (415, _KIND)),
        (("a.gif", _picture("GIF")), (415, _KIND)),
        (("a.pdf", PROOF.ljust(_MOST + 1)), (413, "insurer_proof_too_large")),
    ],
)
async def test_what_is_not_taken(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    proof: tuple[str, bytes] | None,
    refusal: tuple[int, str],
) -> None:
    company, carousel = await insured(client, instagram, channels)
    refused = await record(client, company.headers, carousel, Given(proof=proof))
    assert _said(refused) == refusal
    assert await _rows() == []


# Scenario: The proof of the approval
async def test_the_largest_file(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    largest = Given(proof=("...", PROOF.ljust(_MOST)))
    kept = await record(client, company.headers, carousel, largest)
    assert kept.json()["insured"]["approval"]["proof"] == {
        "name": "aprovacao.pdf",
        "size": _MOST,
    }


# Scenario: Open the proof
async def test_it_stays_when_the_approval_does_not_count(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    await change_carousel(carousel, caption="Outra legenda")
    shown = (await seen(client, company.headers, carousel))["insured"]["approval"]
    assert shown["proof"] and not shown["current"]
    await client.delete(approval_url(carousel), headers=company.headers)
    opened = await _download(client, company.headers, carousel)
    assert opened.content == PROOF


# Scenario: The proof of another company
async def test_nobody_else_opens_it(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    other = await studio_company(client)
    assert (await _download(client, other.headers, carousel)).status_code == 404
    nobody = await _download(client, {"Authorization": ""}, carousel)
    assert nobody.status_code == 401
    unknown = f"{approval_url(carousel)}/{carousel}/proof"
    found = await client.get(unknown, headers=company.headers)
    assert found.status_code == 404


# Scenario: The proof of another company
async def test_the_approval_belongs_to_its_carousel(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    await record(client, company.headers, carousel)
    async with get_session_maker()() as session:
        await session.execute(
            update(InsurerApprovalModel).values(company_key="c-other0000001")
        )
        await session.commit()
    assert (await _download(client, company.headers, carousel)).status_code == 404


# Scenario: The proof is gone
@pytest.mark.parametrize("left", [b"", PROOF + b"x"])
async def test_no_proof_no_post(
    client: AsyncClient,
    instagram: FakeInstagram,
    channels: Path,
    made_with: MadeWith,
    left: bytes,
) -> None:
    company, carousel = await insured(client, instagram, channels)
    headers = company.headers
    await record(client, headers, carousel)
    assert (await publish(client, headers, carousel)).status_code == 202
    async with get_session_maker()() as session:
        await session.execute(update(InsurerApprovalModel).values(proof=left))
        await session.commit()
    shown = await seen(client, headers, carousel)
    assert shown["refusal"] == _GONE
    approval = shown["insured"]["approval"]
    assert (approval["proof"], approval["current"]) == (None, False)
    assert (await _download(client, headers, carousel)).status_code == 404
    await one_round(made_with)
    after = await seen(client, headers, carousel)
    assert (after["state"], after["problem"]) == ("failed", _GONE)
    assert _said(await publish(client, headers, carousel)) == (409, _GONE)
    assert not instagram.writes()
    await record(client, headers, carousel)
    assert (await publish(client, headers, carousel)).status_code == 202


# Scenario: Recorded too often
async def test_recorded_too_often(
    client: AsyncClient, instagram: FakeInstagram, channels: Path
) -> None:
    company, carousel = await insured(client, instagram, channels)
    for _ in range(10):
        assert (await record(client, company.headers, carousel)).status_code == 201
    more = await record(client, company.headers, carousel)
    assert _said(more) == (409, "insurer_approval_too_many")
    shown = await seen(client, company.headers, carousel)
    assert shown["insured"]["approval"]["current"]
    assert len(await _rows()) == 10
