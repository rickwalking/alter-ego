"""The documents of a company over HTTP and in research, beside two other studios.

Gherkin: tests/features/company_knowledge_ae0817.feature
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from rag_backend.domain.models import Document
from sqlalchemy import select

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.research_sources import (
    FirstResearch,
    first_research,
)
from rag_backend.domain.company_documents import is_company_document
from rag_backend.domain.models import UserRole
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    CompanyDocumentModel,
    DocumentModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import COOKIE_CHOSEN_COMPANY, company_chosen
from rag_backend.modules.studio_companies import Wanted, company_passages
from rag_backend.modules.studio_companies.api import document_router
from rag_backend.modules.studio_companies.constants import (
    MOST_DOCUMENT_BYTES,
    MOST_DOCUMENTS_KEPT,
)
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.documents import DOCUMENTS, keep, pdf, send
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import Json, companies
from tests.support.studio_company import studio_company

__all__ = ["companies"]

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("companies")]

_UNKNOWN = (404, "company_document_not_found")
_CAROUSELS = "/api/carousels"
_TOPIC = "Franquia do contrato"
_CAROUSEL = {
    "topic": _TOPIC,
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_OURS = "A franquia do contrato azul."
_THEIRS = "A franquia do contrato verde."
_OWNERS = "A franquia do contrato do dono."


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(limiter, "enabled", False)


async def _member(company: str = TEST_COMPANY) -> dict[str, str]:
    return signed_in(await company_user(company))


async def _listed(client: AsyncClient, headers: dict[str, str]) -> list[Json]:
    answer = await client.get(DOCUMENTS, headers=headers)
    assert answer.status_code == 200, answer.text
    assert answer.json()["total"] == len(answer.json()["items"])
    return list(answer.json()["items"])


async def _stored() -> list[str]:
    async with get_session_maker()() as session:
        rows = await session.scalars(select(CompanyDocumentModel.text))
        return list(rows)


def _said(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["detail"]


async def _owners_document() -> None:
    """A document in the personal knowledge base, about the same subject."""
    async with get_session_maker()() as session:
        session.add(DocumentModel.from_entity(Document(title="Dono", content=_OWNERS)))
        await session.commit()


class _Researcher:
    """A web without pages, and a reader who finds every source fitting."""

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], _params: object
    ) -> list[dict[str, str]]:
        return sources

    async def judge_sources(self, request: ResearchToJudge) -> SourceFit:
        return SourceFit(frozenset(range(len(request.sources))), ())

    async def read_research_wish(self, _request: ResearchToJudge) -> ResearchWish:
        raise NotImplementedError

    async def synthesize_research(
        self, _sources: list[dict[str, str]], _note: str = ""
    ) -> list[dict[str, object]]:
        raise NotImplementedError

    async def update_state(self, _project: str, _values: dict[str, object]) -> None:
        raise NotImplementedError


async def _researched(project_id: str) -> Sequence[dict[str, str]]:
    """The sources the research of a stored carousel starts with."""
    given = EditorialWorkflowStartInput(
        topic=_TOPIC, audience="a", brief="b", sources=[]
    )
    async with get_session_maker()() as session:
        request = FirstResearch(
            project_id=project_id,
            workflow_input=given,
            db=session,
            research_tool=object(),
        )
        return (await first_research(_Researcher(), request)).sources


async def _created(client: AsyncClient, headers: dict[str, str], **body: object) -> str:
    made = await client.post(_CAROUSELS, json={**_CAROUSEL, **body}, headers=headers)
    assert made.status_code == 201, made.text
    return str(made.json()["id"])


async def _documents_in(
    client: AsyncClient, headers: dict[str, str], **body: object
) -> list[str]:
    sources = await _researched(await _created(client, headers, **body))
    return [each["content"] for each in sources if is_company_document(each)]


# Scenario: A document is sent, listed and removed
# Scenario: A removed document
async def test_sent_listed_and_removed(client: AsyncClient) -> None:
    headers = await _member()
    empty = (await client.get(DOCUMENTS, headers=headers)).json()
    assert empty == {
        "items": [],
        "total": 0,
        "limits": {"documents": 20, "megabytes": 5, "pages": 200},
    }
    sent = await send(client, headers, ("Nossa franquia.pdf", pdf(_OURS, "b")))
    assert sent.status_code == 201, sent.text
    made = sent.json()
    shown = ("title", "kind", "pages", "characters", "state")
    assert [made[each] for each in shown] == [
        "Nossa franquia",
        "pdf",
        2,
        len(f"{_OURS}\n\nb"),
        "ready",
    ]
    assert "text" not in made
    named = await send(client, headers, ("b.txt", _OURS.encode()), title="Outra")
    assert {each["title"] for each in await _listed(client, headers)} == {
        "Nossa franquia",
        "Outra",
    }
    carousel = await _created(client, headers)
    before = await _researched(carousel)
    assert len([each for each in before if is_company_document(each)]) == 2

    for each in (made, named.json()):
        place = f"{DOCUMENTS}/{each['id']}"
        assert (await client.delete(place, headers=headers)).status_code == 204
        assert _said(await client.delete(place, headers=headers)) == _UNKNOWN
    assert await _listed(client, headers) == []
    assert await _stored() == []
    assert not any(map(is_company_document, await _researched(carousel)))
    async with get_session_maker()() as session:
        assert await session.get(CarouselProjectModel, carousel) is not None


# Scenario: Who may change the documents
async def test_who_may_change_them(client: AsyncClient) -> None:
    editor = auth_headers_for(
        await create_test_user(
            f"editor-{uuid4().hex[:8]}@integration.test", UserRole.EDITOR
        )
    )
    chosen = {**editor, "Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
    file = ("a.txt", _OURS.encode())
    place = f"{DOCUMENTS}/{uuid4()}"
    del client.headers["Authorization"]
    for headers, status in (({}, 401), (chosen, 403)):
        for answer in (
            await client.get(DOCUMENTS, headers=headers),
            await send(client, headers, file),
            await client.delete(place, headers=headers),
        ):
            assert answer.status_code == status, answer.text
    assert await _stored() == []


# Scenario: The administrator works in the company
# Scenario: The personal studio and the documents of a company
async def test_the_administrator_and_the_personal_studio(client: AsyncClient) -> None:
    admin = await admin_headers()
    there = {**admin, "Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
    await _owners_document()
    sent = await send(client, there, ("a.txt", _OURS.encode()))
    assert sent.status_code == 201, sent.text
    member = await _member()
    assert len(await _listed(client, member)) == 1

    refused = (409, "only_a_company_has_these_rubrics")
    assert _said(await client.get(DOCUMENTS, headers=admin)) == refused
    place = f"{DOCUMENTS}/{sent.json()['id']}"
    assert _said(await client.delete(place, headers=admin)) == refused
    personal = await client.get("/api/documents", headers=admin)
    assert personal.status_code == 200, personal.text
    assert "azul" not in personal.text
    assert sent.json()["id"] not in personal.text
    assert (await client.get("/api/documents", headers=member)).status_code == 403


# Scenario: The documents of another company
async def test_the_documents_of_another_company(client: AsyncClient) -> None:
    ours = await _member()
    sent = await send(client, ours, ("a.txt", _OURS.encode()))
    place = f"{DOCUMENTS}/{sent.json()['id']}"
    invited = (await studio_company(client)).headers
    for theirs in (await _member(NEW_COMPANY), invited):
        pointed = {**theirs, "Cookie": f"{COOKIE_CHOSEN_COMPANY}={TEST_COMPANY}"}
        for headers in (theirs, pointed):
            assert await _listed(client, headers) == []
            assert _said(await client.delete(place, headers=headers)) == _UNKNOWN
        named = {"company": TEST_COMPANY, "company_key": TEST_COMPANY}
        asked = await client.get(DOCUMENTS, params=named, headers=theirs)
        assert asked.json()["items"] == []
    assert len(await _listed(client, ours)) == 1


# Scenario: A search finds only what belongs to the company
@pytest.mark.usefixtures("client")
async def test_a_search_finds_only_its_own() -> None:
    await keep(TEST_COMPANY, "Azul", _OURS)
    await keep(NEW_COMPANY, "Verde", _THEIRS)
    await _owners_document()
    async with get_session_maker()() as session:
        with company_chosen(NEW_COMPANY):
            found = await company_passages(session, TEST_COMPANY, Wanted(_TOPIC))
        assert [(each.title, each.passages) for each in found] == [("Azul", (_OURS,))]
        for nobody in ("", "%", "all", "personal"):
            assert await company_passages(session, nobody, Wanted(_TOPIC)) == ()


# Scenario: A carousel gets the documents of its own company
# Scenario: A carousel of the owner gets no document
async def test_a_carousel_gets_only_its_own(client: AsyncClient) -> None:
    ours, invited = await _member(), (await studio_company(client)).headers
    for headers, text in ((ours, _OURS), (invited, _THEIRS)):
        sent = await send(client, headers, ("Regra.txt", text.encode()))
        assert sent.status_code == 201, sent.text
    await _owners_document()
    admin = await admin_headers()
    for headers, own in ((ours, _OURS), (invited, _THEIRS), (admin, None)):
        sources = await _researched(await _created(client, headers))
        everything = "\n".join(each["content"] for each in sources)
        for text in (_OURS, _THEIRS, _OWNERS):
            assert (text in everything) == (text == own)
        assert sum(map(is_company_document, sources)) == (own is not None)


# Scenario: The documents are turned off for one carousel
# Scenario: Without documents
async def test_turned_off_and_without_documents(client: AsyncClient) -> None:
    headers = await _member()
    usual = await _created(client, headers)
    sources = await _researched(usual)
    assert not any(map(is_company_document, sources))

    await keep(TEST_COMPANY, "Azul", _OURS)
    assert await _documents_in(client, headers, company_documents=False) == []
    assert len(await _documents_in(client, headers)) == 1

    admin = await admin_headers()
    off = await _created(client, headers, company_documents=False)
    owners = await _created(client, admin, company_documents=False)
    async with get_session_maker()() as session:
        noted = [
            (await session.get_one(CarouselProjectModel, each))
            .business_profile_snapshot["profile"]["sources"]
            .get("documents", "nothing")
            for each in (usual, off, owners)
        ]
    assert noted == ["nothing", "unused", "nothing"]


# Scenario: What a file really is
# Scenario: Limits
# Scenario: A PDF that cannot be used
async def test_what_is_refused_is_not_stored(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await _member()
    large = b"a" * (MOST_DOCUMENT_BYTES + 1)
    for name, raw, said in (
        ("a.pdf", b"sou um texto", (415, "company_document_kind_not_accepted")),
        ("a.txt", large, (413, "company_document_too_large")),
        ("a.txt", b"a" * 200_001, (422, "company_document_too_long")),
        ("a.pdf", b"%PDF-1.4 nada", (422, "company_document_unreadable")),
        ("a.pdf", pdf(""), (422, "company_document_without_text")),
    ):
        answer = await send(client, headers, (name, raw))
        assert _said(answer) == said
        assert answer.json()["code"] == said[1]
    assert await _stored() == []

    for number in range(MOST_DOCUMENTS_KEPT):
        await keep(TEST_COMPANY, str(number), _OURS)

    async def never(_file: object) -> None:
        raise AssertionError

    monkeypatch.setattr(document_router, "read_document", never)
    full = await send(client, headers, ("a.txt", _OURS.encode()))
    assert _said(full) == (409, "company_document_limit_reached")
    assert len(await _stored()) == MOST_DOCUMENTS_KEPT
