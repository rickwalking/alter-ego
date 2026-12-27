"""A run tells what it is doing.

Gherkin: tests/features/run_work_ae0739.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.language_models import BaseChatModel

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.research_enrichment import enrich_sources
from rag_backend.api.routes.carousels.editorial_workflow_run_metadata import (
    RunMetadataInput,
    apply_run_metadata,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowStateResponse
from rag_backend.application.services.carousel.carousel_run_work import (
    follow_run_work,
    get_run_work,
    telling_work,
)
from rag_backend.application.services.carousel.content_gate_repair import (
    GateRepairCommand,
    run_gate_repair,
)
from rag_backend.application.services.carousel.editorial_distribution_generation import (
    _generate_en_translations,
)
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    SlideDraftGenerationParams,
    generate_slide_drafts,
)
from rag_backend.application.services.carousel.editorial_workflow_stream import (
    stream_workflow_phase_updates,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.application.services.carousel.workflow_sse_hub import (
    get_workflow_sse_hub,
    install_workflow_sse_hub,
    reset_workflow_sse_hub,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams
from rag_backend.domain.run_work import (
    WORK_CHECKING,
    WORK_TELLING_APART,
    WORK_WRITING,
    RunWork,
    WorkCount,
    phase_being_made,
    site_of,
    tell_work,
    work_listener,
)
from rag_backend.modules.generation_queue.infrastructure.progress_relay import (
    RelayingWorkflowSseHub,
    decode,
    deliver,
)
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    PROD_ANSWERS,
    FakeRepairer,
    prod_slides,
)

pytestmark = [pytest.mark.unit]

_PROJECT = "p1"
_CHECKING = {"act": WORK_CHECKING}


@pytest.fixture
def told() -> Iterator[list[RunWork]]:
    """Everything the steps tell while the test runs."""
    heard: list[RunWork] = []

    async def hear(work: RunWork) -> None:
        heard.append(work)

    token = work_listener.set(hear)
    yield heard
    work_listener.reset(token)


@pytest.fixture(autouse=True)
def _fresh_hub() -> Iterator[None]:
    reset_workflow_sse_hub()
    yield
    reset_workflow_sse_hub()


class TestWhatStepsTell:
    async def test_reading_and_searching(self, told: list[RunWork]) -> None:
        """Scenario: Reading a source tells its site"""
        web = MagicMock(
            scrape_url=AsyncMock(return_value="um texto"),
            search_web=AsyncMock(
                return_value=[
                    {
                        "url": "https://a.com/1",
                        "title": "Pilotos de inteligência artificial",
                        "snippet": "Pilotos de inteligência artificial nas empresas",
                    },
                    {"url": "https://b.com", "title": "Bolo", "snippet": "Receita"},
                ]
            ),
        )
        source = {
            "title": "Um",
            "content": "https://www.exame.com/ia",
            "url": "https://www.exame.com/ia",
            "source_type": "url",
        }

        await enrich_sources(
            [source],
            ResearchEnrichmentParams(
                topic="Pilotos de inteligência artificial", research_tool=web
            ),
        )

        assert [work.as_payload() for work in told] == [
            {"act": "reading", "site": "exame.com"},
            {"act": "searching"},
            {"act": "searching", "done": 1, "dropped": 1},
        ]

    async def test_summing_up(self, told: list[RunWork]) -> None:
        """Scenario: Summing up counts the sources already read"""
        agent = MagicMock(extract_key_points=AsyncMock(return_value={}))
        sources = [
            {"title": "a", "content": "texto", "url": "https://a.com/1"},
            {"title": "b", "content": "texto", "url": ""},
            {"title": "c", "content": "texto"},
        ]

        await synthesize_research(agent, sources)

        assert [(work.done, work.total, work.site) for work in told] == [
            (0, 3, "a.com"),
            (1, 3, None),
            (2, 3, None),
        ]

    async def test_writing(self, told: list[RunWork]) -> None:
        """Scenario: Slides are counted as they are written"""

        async def draft_slide(slide_index: int, **_: object) -> dict[str, object]:
            await asyncio.sleep(0)
            return {
                "draft_text": " ".join(f"{word}{slide_index}" for word in "abcdefgh")
            }

        outline = [
            {"slide_index": at, "title": f"Título {at}", "slide_type": "content"}
            for at in (1, 2, 3)
        ]

        await generate_slide_drafts(
            cast(ContentDraftAgent, MagicMock(draft_slide=draft_slide)),
            SlideDraftGenerationParams(outline=outline),
        )

        assert {work.act for work in told} == {WORK_WRITING}
        assert [(work.done, work.total) for work in told] == [
            (0, 3),
            (1, 3),
            (2, 3),
            (3, 3),
        ]

    async def test_telling_apart(self, told: list[RunWork]) -> None:
        """Scenario: A slide too close to another is named"""

        async def draft_slide(**_: object) -> dict[str, object]:
            return {"draft_text": "O mesmo texto em todos os slides, palavra a palavra"}

        await generate_slide_drafts(
            cast(ContentDraftAgent, MagicMock(draft_slide=draft_slide)),
            SlideDraftGenerationParams(
                outline=[
                    {"slide_index": at, "title": "Título", "slide_type": "content"}
                    for at in (3, 4)
                ]
            ),
        )

        apart = [work for work in told if work.act == WORK_TELLING_APART]
        assert apart
        assert told[-len(apart) :] == apart
        assert {work.slides for work in apart} <= {(3,), (4,)}

    async def test_rewriting(self, told: list[RunWork]) -> None:
        """Scenario: A rewrite names its slides"""
        await run_gate_repair(
            GateRepairCommand(
                slides=prod_slides(),
                repairer=FakeRepairer(PROD_ANSWERS),
                policy_version=POLICY_V4,
            )
        )

        assert told
        assert {work.act for work in told} == {"rewriting"}
        assert all(work.slides and min(work.slides) >= 1 for work in told)

    async def test_translating(self, told: list[RunWork]) -> None:
        """Scenario: The translation is told"""
        model = MagicMock(ainvoke=AsyncMock(return_value=MagicMock(content="[]")))
        with pytest.raises(ValueError, match="en_translation_parse_failed"):
            await _generate_en_translations(
                cast(BaseChatModel, model),
                [{"slide_index": 1, "title": "Um", "draft_text": "Texto"}],
            )
        assert [work.act for work in told] == ["translating"]

    async def test_nothing_to_count_is_not_told(self, told: list[RunWork]) -> None:
        await WorkCount(WORK_WRITING, 0).begin()
        assert told == []


class TestWhoHearsIt:
    async def test_nobody_listens_outside_of_a_run(self) -> None:
        """Scenario: Nobody listens outside of a run"""
        await tell_work(RunWork(WORK_CHECKING))
        assert get_run_work(_PROJECT) is None

    async def test_the_worker_tells_the_page(self) -> None:
        """Scenario: Work told in the worker reaches the page"""
        sent: list[str] = []

        async def notify(payload: str) -> None:
            sent.append(payload)

        install_workflow_sse_hub(RelayingWorkflowSseHub(notify))
        with telling_work(_PROJECT):
            await tell_work(RunWork(WORK_CHECKING))
            assert get_run_work(_PROJECT) == _CHECKING
        assert get_run_work(_PROJECT) is None

        reset_workflow_sse_hub()
        received = decode(sent[0])
        assert received is not None
        project_id, event = received
        assert event["event"] == "run.work"
        assert event["phase_status"] == "in_progress"
        await deliver(project_id, event, AsyncMock(return_value=None))
        assert get_run_work(_PROJECT) == _CHECKING
        follow_run_work(_PROJECT, {"event": "run.finished"})

    async def test_the_open_page_receives_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: Work told in the worker reaches the page"""
        publish = AsyncMock()
        monkeypatch.setattr(get_workflow_sse_hub(), "publish", publish)
        with telling_work(_PROJECT):
            await tell_work(RunWork(WORK_CHECKING))
        project_id, event = publish.await_args.args
        assert (project_id, event["run_work"]) == (_PROJECT, _CHECKING)

    async def test_the_first_step_is_followed(self) -> None:
        """Scenario: A page that opens during the first step"""
        workflow = MagicMock(get_state=AsyncMock(return_value=None))
        with telling_work(_PROJECT):
            await tell_work(RunWork(WORK_CHECKING))
            updates = stream_workflow_phase_updates(workflow, _PROJECT)
            assert (await anext(updates))["run_work"] == _CHECKING
            following = asyncio.ensure_future(anext(updates))
            await asyncio.sleep(0)
            await tell_work(RunWork(WORK_WRITING))
            told = await asyncio.wait_for(following, timeout=5)
        assert told["run_work"] == {"act": WORK_WRITING}

    async def test_counts_arrive_in_order(self) -> None:
        """Scenario: A count never goes back"""
        arrived: list[object] = []
        waits = iter((0.02, 0.01, 0, 0))

        async def notify(payload: str) -> None:
            await asyncio.sleep(next(waits))
            received = decode(payload)
            assert received is not None
            arrived.append(received[1]["run_work"])

        async def nothing() -> None:
            await asyncio.sleep(0)

        install_workflow_sse_hub(RelayingWorkflowSseHub(notify))
        with telling_work(_PROJECT):
            count = WorkCount(WORK_WRITING, 4)
            await asyncio.gather(*(count.after(nothing) for _ in range(4)))
            assert get_run_work(_PROJECT) == arrived[-1]

        assert [cast(dict[str, int], each)["done"] for each in arrived] == [1, 2, 3, 4]

    @pytest.mark.parametrize(
        "kind", ["phase_change", "review_required", "run.started", "run.finished"]
    )
    def test_work_ends_with_its_step(self, kind: str) -> None:
        """Scenario: Work ends with its step"""
        follow_run_work(_PROJECT, {"event": "run.work", "run_work": _CHECKING})
        follow_run_work(_PROJECT, {"event": "progress"})
        assert get_run_work(_PROJECT) == _CHECKING
        follow_run_work(_PROJECT, {"event": kind})
        assert get_run_work(_PROJECT) is None


class TestTheState:
    @staticmethod
    def _response(phase: str, status: str) -> EditorialWorkflowStateResponse:
        return EditorialWorkflowStateResponse(
            project_id=_PROJECT, current_phase=phase, phase_status=status
        )

    def test_tells_the_work_and_the_step(self) -> None:
        """Scenario: The state names the step that is made"""
        run = RunMetadataInput(
            run_started_at=None,
            run_stage=None,
            run_work={"act": "rewriting", "slides": [2, 5]},
            action="approve",
            at_gate=True,
        )
        working = apply_run_metadata(self._response("outline", "in_progress"), run)
        assert working.run_phase == "content"
        assert working.run_work is not None
        assert working.run_work.slides == [2, 5]

        waiting = apply_run_metadata(self._response("outline", "awaiting_human"), run)
        assert waiting.run_phase is None
        assert waiting.run_work is None

    @pytest.mark.parametrize(
        ("status", "action", "made"),
        [
            ("in_progress", "approve", "content"),
            ("approved", "approve", "content"),
            ("in_progress", "revise", "content"),
            ("in_progress", None, "content"),
        ],
    )
    def test_past_its_gate_the_workflow_names_the_step(
        self, status: str, action: str | None, made: str
    ) -> None:
        """Scenario: A run past its gate"""
        run = RunMetadataInput(None, None, action=action, running=True)
        assert apply_run_metadata(self._response("content", status), run).run_phase == (
            made
        )

    def test_a_company_fix_of_an_approved_carousel(self) -> None:
        """Scenario: The state names the step that is made"""
        run = RunMetadataInput(None, None, action="company_fix", running=True)
        fixing = apply_run_metadata(self._response("final_review", "approved"), run)
        assert fixing.run_phase == "content"

    def test_a_start_makes_the_research(self) -> None:
        """Scenario: A carousel that starts"""
        run = RunMetadataInput(None, None, running=True)
        starting = apply_run_metadata(self._response("brief", "in_progress"), run)
        assert starting.run_phase == "research"

    @pytest.mark.parametrize(
        ("phase", "action", "made"),
        [
            ("research", "approve", "outline"),
            ("design", "approve", "images"),
            ("final_review", "approve", "published"),
            ("published", "approve", None),
            ("somewhere", "approve", None),
            ("content", "revise", "content"),
            ("images", "revise", "images"),
            ("design", "revise", None),
            ("final_review", "revise", None),
            ("final_review", "company_fix", "content"),
            ("content", "redrive", None),
            ("content", None, None),
        ],
    )
    def test_the_step_made(
        self, phase: str, action: str | None, made: str | None
    ) -> None:
        """Scenario: The state names the step that is made"""
        assert phase_being_made(phase, action) == made


@pytest.mark.parametrize(
    ("address", "site"),
    [
        ("https://www.exame.com/ia?x=1", "exame.com"),
        ("http://g1.globo.com", "g1.globo.com"),
        ("ftp://a.com", None),
        ("um texto", None),
        ("", None),
    ],
)
def test_the_site_of_an_address(address: str, site: str | None) -> None:
    """Scenario: Reading a source tells its site"""
    check: Callable[[str], str | None] = site_of
    assert check(address) == site
