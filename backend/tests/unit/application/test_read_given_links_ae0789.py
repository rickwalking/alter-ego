"""A link the person adds is read, or they are told.

Gherkin: tests/features/read_given_links_ae0789.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from rag_backend.agents.research_enrichment import enrich_sources
from rag_backend.agents.source_synthesis_agent import synthesis_prompt
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
)
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.application.services.carousel.source_book import source_book
from rag_backend.application.services.tools import research_fetch, research_tool
from rag_backend.application.services.tools.research_fetch import (
    BusyPageError,
    FetchedDocument,
    GuardedDocumentFetcher,
    UnsupportedResearchContentError,
)
from rag_backend.application.services.tools.research_route_guard import (
    ScrapeRouteGuard,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.url_safety import RESEARCH_BUSY_PAUSES_SECONDS
from rag_backend.domain.page_details import (
    PageDetails,
    ReadPage,
    read_page_details,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams
from rag_backend.domain.round_answer import RoundOutcome, outcome_at
from rag_backend.domain.source_reference import is_unread, labelled_texts
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.container import Container
from rag_backend.modules.autopilot.domain.gate import (
    GateAction,
    GateSnapshot,
    SnapshotParts,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.autopilot.domain.snapshot import assemble_snapshot
from rag_backend.modules.autopilot.step_check import (
    HeldBy,
    StepVerdict,
    step_check,
)

pytestmark = pytest.mark.asyncio

_NAME = "AlterEgo/1.0 (+https://example.com)"
_LINK = "https://pt.wikipedia.org/wiki/Aqueduto"
_UNREAD = {"title": "Artigo", "content": _LINK, "source_type": "url", "url": _LINK}
_READ = {**_UNREAD, "content": "O aqueduto tem 42 arcos."}
_FOUND = {
    "title": "Blog",
    "content": "Tem 40 arcos.",
    "source_type": "web_search",
    "url": "https://blog.example.com/a",
}


async def _public(_host: str) -> tuple[str, ...]:
    return ("93.184.216.34",)


@pytest.fixture
def pauses(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """The pauses asked for, without waiting."""
    sleep = AsyncMock()
    monkeypatch.setattr(research_fetch.asyncio, "sleep", sleep)
    return sleep


class _Site:
    """Answers each request with the next of ``answers``; the last one repeats."""

    def __init__(self, *answers: tuple[int, dict[str, str]]) -> None:
        self.answers, self.asked = answers, 0

    async def __call__(self, _request: httpx.Request) -> httpx.Response:
        status, headers = self.answers[min(self.asked, len(self.answers) - 1)]
        self.asked += 1
        return httpx.Response(
            status, content=b"Oi", headers={"content-type": "text/html", **headers}
        )

    async def fetch(self) -> FetchedDocument:
        client = httpx.AsyncClient(transport=httpx.MockTransport(self))
        return await GuardedDocumentFetcher(ScrapeRouteGuard(_public), client).fetch(
            _LINK
        )


# Scenario: A busy page is asked again
@pytest.mark.parametrize("status", [429, 503])
@pytest.mark.parametrize(("asked", "waited"), [("", 2.0), ("10", 10.0), ("Mon", 2.0)])
async def test_a_busy_page_is_asked_again(
    pauses: AsyncMock, status: int, asked: str, waited: float
) -> None:
    site = _Site((status, {"retry-after": asked}), (200, {}))

    assert (await site.fetch()).html == "Oi"
    pauses.assert_awaited_once_with(waited)


# Scenario: A page that stays busy is given up
async def test_a_page_that_stays_busy_is_given_up(pauses: AsyncMock) -> None:
    site = _Site((429, {}))

    with pytest.raises(BusyPageError):
        await site.fetch()

    assert site.asked == len(RESEARCH_BUSY_PAUSES_SECONDS) + 1
    assert [call.args[0] for call in pauses.await_args_list] == [2.0, 4.0]


# Scenario: A page that asks for a long wait is not waited for
@pytest.mark.parametrize("answer", [(429, {"retry-after": "3600"}), (404, {})])
async def test_some_answers_are_final(
    pauses: AsyncMock, answer: tuple[int, dict[str, str]]
) -> None:
    site = _Site(answer)

    with pytest.raises(UnsupportedResearchContentError):
        await site.fetch()

    assert site.asked == 1
    pauses.assert_not_awaited()


class _Reader:
    """A tool that reads text and facts together."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.read: list[str] = []

    async def read_page(self, url: str) -> ReadPage:
        self.read.append(url)
        return ReadPage(text=self.text, details=PageDetails(publisher="Jornal"))

    async def page_details(self, url: str) -> PageDetails:
        self.read.append(url)
        return PageDetails()

    async def scrape_url(self, _url: str) -> str:
        raise AssertionError

    async def search_web(self, _query: str, _types: object) -> list[dict[str, str]]:
        return []


async def _researched(tool: _Reader, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.setattr(
        "rag_backend.agents.research_enrichment.is_safe_research_target",
        AsyncMock(return_value=True),
    )
    given = {"title": "Artigo", "content": _LINK, "source_type": "url"}
    (source,) = await enrich_sources(
        [given], ResearchEnrichmentParams(topic="arcos", research_tool=tool)
    )
    return source


# Scenario: A link is requested once
async def test_a_link_is_requested_once(monkeypatch: pytest.MonkeyPatch) -> None:
    tool = _Reader(_READ["content"])

    source = await _researched(tool, monkeypatch)

    assert source == {**_READ, "publisher": "Jornal"}
    assert tool.read == [_LINK]


async def test_a_page_without_text_is_not_read(monkeypatch: pytest.MonkeyPatch) -> None:
    assert is_unread(await _researched(_Reader("  \n"), monkeypatch))


async def test_plain_text_is_read_with_one_fetch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fetch = AsyncMock(
        return_value=FetchedDocument(
            final_url=_LINK, html="Texto", media_type="text/plain"
        )
    )
    monkeypatch.setattr(research_tool, "fetch_public_document", fetch)

    page = await research_tool.PlaywrightResearchTool(_NAME).read_page(_LINK)

    assert page == ReadPage(text="Texto")
    fetch.assert_awaited_once_with(_LINK, _NAME)


@pytest.mark.parametrize(
    ("source", "unread"),
    [
        (_UNREAD, True),
        ({"content": f" {_LINK}\n"}, True),
        ({"content": "example.com/a", "source_type": "url"}, True),
        (_READ, False),
        ({"content": "Nota"}, False),
        ({"content": ""}, False),
        ({}, False),
    ],
)
async def test_what_an_unread_link_is(source: dict[str, str], unread: bool) -> None:
    assert is_unread(source) is unread


# Scenario: A link that cannot be read is never summed up
async def test_an_unread_link_is_never_summed_up() -> None:
    reader = MagicMock(
        extract_key_points=AsyncMock(return_value={"key_points": ["x"], "summary": "s"})
    )

    unread, read = await synthesize_research(reader, [_UNREAD, _READ])

    assert unread == {
        "source": "Artigo",
        "url": _LINK,
        "key_points": [],
        "summary": "",
        "unread": True,
    }
    assert "unread" not in read
    reader.extract_key_points.assert_awaited_once()


def _start(*sources: dict[str, str]) -> EditorialWorkflowStartInput:
    return EditorialWorkflowStartInput(
        topic="Arcos", audience="a", brief="b", sources=list(sources)
    )


# Scenario: A link that was not read is no source
async def test_an_unread_link_is_no_source() -> None:
    given = _start(_UNREAD, _FOUND)

    (text,) = ModeOutlineRequest(workflow_input=given).source_texts()
    book = source_book(given, None)

    assert "Tem 40 arcos." in text
    assert "MAIN MATERIAL" not in text
    assert book is not None
    assert [page.address for page in book.references] == [_FOUND["url"]]


# Scenario: The person's material weighs more
async def test_the_persons_material_weighs_more() -> None:
    typed = {"title": "Nota", "content": "Eu fui lá."}

    link, note, found = labelled_texts([_READ, typed, _FOUND], "pt")

    assert link.startswith("[MAIN MATERIAL")
    assert note.startswith("[MAIN MATERIAL")
    assert found.startswith("[Found by search")
    assert "Tem 40 arcos." in found
    assert not labelled_texts([_FOUND], "pt")[0].startswith("[Found")


class _Researcher:
    def __init__(self) -> None:
        self.summed: list[dict[str, str]] = []
        self.state: dict[str, object] = {}

    async def synthesize_research(
        self, sources: list[dict[str, str]], _note: str = ""
    ) -> list[dict[str, object]]:
        self.summed.extend(sources)
        return [{"source": "novo"} for _ in sources]

    async def update_state(self, _project: str, values: dict[str, object]) -> None:
        self.state = values


async def _paste(sent: object, *sources: dict[str, str]) -> _Researcher:
    prior: dict[str, object] = {
        "current_phase": PHASE_RESEARCH,
        "brief": {"topic": "Arcos", "sources": list(sources)},
        "research_findings": [{"source": f"velho {n}"} for n in range(len(sources))],
    }
    researcher = _Researcher()
    params = ResumeWorkflowInput(
        project_id="p1",
        action=REVIEW_ACTION_REVISE,
        reviewer_id="r1",
        structured_feedback={"pasted_texts": sent},
    )
    await research_again(researcher, prior, MoreResearch.decided(params, None))
    return researcher


# Scenario: Pasted text takes the place of the link
async def test_pasted_text_takes_the_place_of_the_link() -> None:
    sent = [{"position": 2, "text": "Colado"}]

    done = await _paste(sent, _FOUND, _UNREAD)

    pasted = {**_UNREAD, "content": "Colado", "source_type": "document"}
    assert done.summed == [pasted]
    assert done.state["research_findings"] == [
        {"source": "velho 0"},
        {"source": "novo"},
    ]
    assert done.state["brief"] == {"topic": "Arcos", "sources": [_FOUND, pasted]}
    assert outcome_at(done.state, PHASE_RESEARCH) is RoundOutcome.CHANGED


# Scenario: Text pasted for a source that was read changes nothing
@pytest.mark.parametrize("position", [1, 9])
async def test_a_source_that_was_read_stays(position: int) -> None:
    done = await _paste([{"position": position, "text": "Colado"}], _READ)

    assert done.summed == []
    assert "brief" not in done.state
    assert outcome_at(done.state, PHASE_RESEARCH) is RoundOutcome.UNCHANGED


# Scenario: Findings are in Portuguese
async def test_the_summary_is_asked_for_in_portuguese() -> None:
    prompt = synthesis_prompt("T", "The text", "url")

    assert "Brazilian Portuguese" in prompt
    assert "Use only what CONTENT says" in prompt
    assert "The text" in prompt


# Scenario: A wiki page has no author and no day
async def test_a_wiki_page_has_no_author_and_no_day() -> None:
    data = json.dumps({
        "author": {"name": "Contribuidores"},
        "publisher": {"name": "Wikimedia Foundation, Inc."},
        "datePublished": "2005-03-02T02:16:19Z",
    })
    html = f'<script type="application/ld+json">{data}</script>'

    assert read_page_details(html).published == "2005-03-02"
    wiki = f'<meta name="generator" content="MediaWiki 1.48">{html}'
    assert read_page_details(wiki) == PageDetails()


async def _names_sent(url: str, moved_to: str = "") -> list[str]:
    names: list[str] = []

    async def answer(request: httpx.Request) -> httpx.Response:
        names.append(request.headers["user-agent"])
        if moved_to and len(names) == 1:
            return httpx.Response(302, headers={"location": moved_to})
        return httpx.Response(200, content=b"Oi", headers={"content-type": "text/html"})

    client = httpx.AsyncClient(
        transport=httpx.MockTransport(answer), headers={"User-Agent": "Browser"}
    )
    fetcher = GuardedDocumentFetcher(ScrapeRouteGuard(_public), client, _NAME)
    await fetcher.fetch(url)
    return names


# Scenario: Wikipedia is told who is asking
@pytest.mark.parametrize(
    "url", [_LINK, "https://wikipedia.org/", "https://commons.wikimedia.org/a"]
)
async def test_wikipedia_is_told_who_is_asking(url: str) -> None:
    assert await _names_sent(url) == [_NAME]


# Scenario: Other sites get the usual headers
@pytest.mark.parametrize(
    "url", ["https://example.com/", "https://wikipedia.org.example.com/"]
)
async def test_other_sites_get_the_usual_headers(url: str) -> None:
    assert await _names_sent(url) == ["Browser"]
    assert await _names_sent(url, moved_to=_LINK) == ["Browser", _NAME]


async def test_the_name_is_a_setting_with_a_web_address() -> None:
    default = Settings.model_fields["research_wikimedia_user_agent"].default

    assert default == "AlterEgo/1.0 (+https://marinssolutions.com)"
    assert Container.research_tool.kwargs["wikimedia_agent"] is not None


def _gate(*findings: object) -> GateSnapshot:
    state = {
        "current_phase": PHASE_RESEARCH,
        "phase_status": "awaiting_human",
        "research_findings": list(findings),
    }
    return assemble_snapshot(
        SnapshotParts(
            state=state, images=(), slides_total=6, lock_version=1, stale=False
        )
    )


# Scenario: The autopilot waits for the person when a link was not read
# Scenario: A link the scout found does not stop the owner's autopilot
async def test_an_unread_link_stops_the_dashboard_autopilot_only() -> None:
    page = {"source": "a", "summary": "s", "key_points": ["p"]}
    gate = _gate(page, page, page, {"source": "b", "unread": True})

    assert decide(gate).action is GateAction.APPROVE
    found = step_check(gate, decide(gate))
    assert (found.verdict, found.held_by) == (StepVerdict.HELD, HeldBy.UNREAD_LINK)


async def test_a_read_research_goes_on() -> None:
    page = {"source": "a", "summary": "s", "key_points": ["p"]}
    gate = _gate(page, page, page)

    assert step_check(gate, decide(gate)).verdict is StepVerdict.PASSED
