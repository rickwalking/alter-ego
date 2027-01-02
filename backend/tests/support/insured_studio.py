"""An insurance company of the studio, its approved carousel and who approves it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient, Response

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.company_channels import channel_steps, run_round
from tests.support.company_instagram import Connected, connected, finished
from tests.support.company_instagram import publication_url as url_of
from tests.support.fake_instagram import FakeInstagram, token_of
from tests.support.slide_editor_pages import Json
from tests.support.studio_company import ANSWERS

ANSWERS_URL = "/api/business-profile/answers"
FACTS: dict[str, object] = {
    "sells": True,
    "registration": "SUSEP 10.0000000",
    "insurer": "Seguradora de Teste",
    "approver_name": "Pessoa de Teste",
    "approver_role": "Compliance",
}
TOKEN, ACCOUNT = token_of("corretora"), "17843333333333333"
_APPROVED_ON = "2026-12-30"
PROOF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


class MadeWith:
    """What the workflow says a carousel was made with; a test may break it."""

    def __init__(self) -> None:
        self.state: dict[str, object] | None = {"brief": {"sources": []}}
        self.broken = False

    async def __call__(self, project_id: str) -> dict[str, object] | None:
        del project_id
        if self.broken:
            raise ConnectionError
        return self.state


@pytest.fixture
def made_with(client: AsyncClient) -> MadeWith:
    """Stands for the store of the workflows, for the pages and the worker."""
    found, transport = MadeWith(), client._transport
    assert isinstance(transport, ASGITransport)
    vars(transport)["app"].state.company_workflow_states = found
    return found


async def answer(
    client: AsyncClient, headers: dict[str, str], **changed: object
) -> Response:
    """Save the studio with these answers."""
    return await client.put(ANSWERS_URL, json={**ANSWERS, **changed}, headers=headers)


async def insurer(client: AsyncClient, fake: FakeInstagram) -> Connected:
    """A studio that said it sells insurance and stated every fact."""
    company = await connected(client, fake, TOKEN, ACCOUNT)
    saved = await answer(client, company.headers, insurance=FACTS)
    assert saved.status_code == 200, saved.text
    return company


async def insured(
    client: AsyncClient, fake: FakeInstagram, folder: Path
) -> tuple[Connected, str]:
    """That studio with a carousel somebody approved in the final review."""
    company = await insurer(client, fake)
    return company, await finished(client, company.headers, folder)


async def seen(client: AsyncClient, headers: dict[str, str], carousel: str) -> Json:
    """What the page of the carousel shows."""
    found = await client.get(url_of(carousel), headers=headers)
    assert found.status_code == 200, found.text
    return dict(found.json())


@dataclass(frozen=True)
class Given:
    """What the form sends; ``content`` is what the page shows unless it says so."""

    content: str | None = None
    approved_on: str = _APPROVED_ON
    proof: tuple[str, bytes] | None = ("E-mail da seguradora.pdf", PROOF)


async def record(
    client: AsyncClient,
    headers: dict[str, str],
    carousel: str,
    given: Given | None = None,
) -> Response:
    """Say that the insurer approved it."""
    sent = given or Given()
    content = sent.content
    if content is None:
        content = (await seen(client, headers, carousel))["insured"]["content"]
    return await client.post(
        approval_url(carousel),
        data={"content": content, "approved_on": sent.approved_on},
        files={} if sent.proof is None else {"proof": sent.proof},
        headers=headers,
    )


def approval_url(carousel: str) -> str:
    return f"{url_of(carousel)}/insurer-approval"


async def one_round(made_with: MadeWith) -> None:
    """One round of the worker, with every step."""
    await run_round(channel_steps(get_session_maker(), get_settings(), made_with))


__all__ = [
    "ACCOUNT",
    "ANSWERS_URL",
    "FACTS",
    "PROOF",
    "TOKEN",
    "Given",
    "MadeWith",
    "answer",
    "approval_url",
    "insured",
    "insurer",
    "made_with",
    "one_round",
    "record",
    "seen",
]
