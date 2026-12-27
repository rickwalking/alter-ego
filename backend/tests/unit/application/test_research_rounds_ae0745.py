"""The research keeps what is about the topic and answers the person.

Gherkin: tests/features/feedback_rounds_ae0745.feature
"""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from rag_backend.application.services.carousel import research_again as again
from rag_backend.application.services.carousel import research_sources as sources_of
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.application.services.carousel.research_sources import (
    FirstResearch,
    Researched,
    first_research,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.research_enrichment import SOURCE_TYPE_WEB_SEARCH
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams
from rag_backend.domain.round_answer import RoundOutcome, answer_at, outcome_at
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

pytestmark = [
    pytest.mark.unit,
    pytest.mark.asyncio,
    pytest.mark.usefixtures("own_carousel"),
]

_TOPIC = "Meta paga jornais"


def _page(name: str) -> dict[str, str]:
    return {
        "title": name,
        "content": name,
        "url": f"https://a.com/{name}",
        "source_type": SOURCE_TYPE_WEB_SEARCH,
    }


class _Researcher:
    """A web of named pages, where names starting with "ok" are about the topic."""

    def __init__(
        self, pages: Mapping[str, list[str]], wish: ResearchWish | None = None
    ) -> None:
        self._pages, self._wish = pages, wish
        self.questions: tuple[str, ...] = ()
        self.asked: list[str] = []
        self.summed: list[tuple[list[str], str]] = []
        self.judges = True
        self.state: dict[str, object] = {}

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]:
        self.asked.append(params.topic)
        return [*sources, *map(_page, self._pages.get(params.topic, []))]

    async def judge_sources(self, request: ResearchToJudge) -> SourceFit:
        if not self.judges:
            raise TimeoutError
        about = {i for i, s in enumerate(request.sources) if s["title"][:2] == "ok"}
        return SourceFit(frozenset(about), self.questions)

    async def read_research_wish(self, _request: ResearchToJudge) -> ResearchWish:
        assert self._wish is not None
        return self._wish

    async def synthesize_research(
        self, sources: list[dict[str, str]], note: str = ""
    ) -> list[dict[str, object]]:
        self.summed.append(([source["title"] for source in sources], note))
        return [{"source": source["title"]} for source in sources]

    async def update_state(self, _project_id: str, values: dict[str, object]) -> None:
        self.state = values


async def _start(
    researcher: _Researcher, *given: dict[str, str], tool: object = object()
) -> Researched:
    return await first_research(
        researcher,
        FirstResearch(
            project_id="p1",
            workflow_input=EditorialWorkflowStartInput(
                topic=_TOPIC, audience="a", brief="b", sources=list(given)
            ),
            research_tool=tool,
        ),
    )


def _titles(sources: object) -> list[str]:
    assert isinstance(sources, list)
    return [source["title"] for source in sources]


async def test_pages_about_something_else_are_left_out() -> None:
    # Scenario: Web pages about something else never reach the research
    researcher = _Researcher({
        _TOPIC: ["children", "ok-1"],
        "meta news deal": ["ok-1", "ok-2", "privacy", "ok-3", "ok-4"],
    })
    researcher.questions = ("meta news deal",)
    given = {"title": "dado", "content": "do dono"}

    found = await _start(researcher, given)

    assert _titles(found.sources) == ["dado", "ok-1", "ok-2", "ok-3"]
    assert researcher.asked == [_TOPIC, "meta news deal"]
    assert found.state_fields == {}


async def test_enough_good_pages_need_no_second_search() -> None:
    researcher = _Researcher({_TOPIC: ["ok-1", "ok-2", "ok-3"]})
    researcher.questions = ("mais",)
    found = await _start(researcher)
    assert _titles(found.sources) == ["ok-1", "ok-2", "ok-3"]
    assert researcher.asked == [_TOPIC]


async def test_nothing_about_the_topic_is_told() -> None:
    # Scenario: Nothing about the topic is said out loud
    researcher = _Researcher({_TOPIC: ["children"], "again": ["privacy"]})
    researcher.questions = ("again",)
    found = await _start(researcher)
    assert found.sources == []
    assert outcome_at(found.state_fields, PHASE_RESEARCH) is RoundOutcome.OFF_TOPIC


@pytest.mark.parametrize("tool", [None, object()])
async def test_the_pages_stay_when_nobody_can_judge(tool: object) -> None:
    # Scenario: Research goes on when the researcher cannot judge
    researcher = _Researcher({_TOPIC: ["children"]})
    researcher.judges = False
    found = await _start(researcher, tool=tool)
    assert _titles(found.sources) == ["children"]
    assert found.state_fields == {}


async def test_a_second_search_nobody_can_judge_adds_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    researcher = _Researcher({_TOPIC: ["ok-1"], "again": ["ok-2"]})
    fits = iter([SourceFit(frozenset({0}), ("again",)), None])

    async def judged(*_args: object) -> SourceFit | None:
        return next(fits)

    monkeypatch.setattr(sources_of, "judged", judged)
    assert _titles((await _start(researcher)).sources) == ["ok-1"]


def _prior(*names: str, **brief: object) -> dict[str, object]:
    return {
        "current_phase": PHASE_RESEARCH,
        "brief": {
            "topic": _TOPIC,
            "brief": "b",
            "sources": [_page(name) for name in names],
            **brief,
        },
        "research_findings": [{"source": name, "old": True} for name in names],
    }


async def _again(
    researcher: _Researcher, prior: dict[str, object], *removed: int
) -> dict[str, object]:
    params = ResumeWorkflowInput(
        project_id="p1",
        action=REVIEW_ACTION_REVISE,
        reviewer_id="r1",
        feedback=None if removed else "Quero o acordo",
        structured_feedback={"removed_sources": list(removed)} if removed else None,
    )
    await research_again(researcher, prior, MoreResearch.decided(params, None))
    return researcher.state


async def test_only_new_pages_are_read() -> None:
    # Scenario: What a person wrote is not sent to the search engine
    researcher = _Researcher(
        {"meta deal": ["one", "ok-2", "privacy"]},
        ResearchWish(questions=("meta deal",)),
    )
    state = await _again(researcher, _prior("one"))
    assert researcher.asked == ["meta deal"]
    assert researcher.summed == [(["ok-2"], "")]
    assert _titles(state["brief"]["sources"]) == ["one", "ok-2"]
    assert state["research_findings"] == [
        {"source": "one", "old": True},
        {"source": "ok-2"},
    ]
    answer = answer_at(state, PHASE_RESEARCH)
    assert (answer["outcome"], answer["added"]) == (RoundOutcome.CHANGED, 1)


async def test_pages_nobody_can_judge_are_still_offered() -> None:
    researcher = _Researcher({"q": ["privacy"]}, ResearchWish(questions=("q",)))
    researcher.judges = False
    state = await _again(researcher, _prior("one"))
    assert _titles(state["brief"]["sources"]) == ["one", "privacy"]


async def test_a_complaint_gets_a_question_back() -> None:
    # Scenario: Feedback that does not say what is missing gets a question back
    researcher = _Researcher({}, ResearchWish(said="O que falta?"))
    state = await _again(researcher, _prior("one"))
    assert researcher.asked == []
    assert set(state) == {"round_answers"}
    answer = answer_at(state, PHASE_RESEARCH)
    assert answer["outcome"] == RoundOutcome.QUESTION
    assert answer["said"] == "O que falta?"


async def test_unwanted_sources_go_and_do_not_come_back() -> None:
    # Scenario: Sources a person does not want are taken out
    wish = ResearchWish(frozenset({0}), ("q",))
    researcher = _Researcher({"q": ["ok-old", "ok-new"]}, wish)
    state = await _again(researcher, _prior("ok-old", "two"))
    assert _titles(state["brief"]["sources"]) == ["two", "ok-new"]
    assert _titles_of_findings(state) == ["two", "ok-new"]
    assert state["brief"]["removed_sources"] == ["https://a.com/ok-old"]

    later = _Researcher({"q": ["ok-old"]}, ResearchWish(questions=("q",)))
    state = await _again(later, {**_prior(), **state, "current_phase": PHASE_RESEARCH})
    assert outcome_at(state, PHASE_RESEARCH) is RoundOutcome.UNCHANGED


def _titles_of_findings(state: Mapping[str, object]) -> list[object]:
    findings = state["research_findings"]
    assert isinstance(findings, list)
    return [finding["source"] for finding in findings]


async def test_a_click_takes_one_source_out() -> None:
    # Scenario: A source is taken out with a click
    researcher = _Researcher({})
    state = await _again(researcher, _prior("one", "two"), 1)
    assert _titles_of_findings(state) == ["two"]
    assert researcher.asked == []
    assert researcher.summed == []
    answer = answer_at(state, PHASE_RESEARCH)
    assert (answer["outcome"], answer["removed"]) == (RoundOutcome.CHANGED, 1)


async def test_taking_out_the_last_source_says_nothing_is_left() -> None:
    state = await _again(_Researcher({}), _prior("one"), 1)
    assert outcome_at(state, PHASE_RESEARCH) is RoundOutcome.OFF_TOPIC


async def test_the_studios_own_sources_stay() -> None:
    # Scenario: The studio's own sources always stay
    prior = _prior("lei", "web")
    prior["brief"]["sources"][0]["source_type"] = SEED_SOURCE_TYPE
    state = await _again(_Researcher({}), prior, 1, 2, 9)
    assert _titles(state["brief"]["sources"]) == ["lei"]


async def test_a_search_that_finds_nothing_is_a_part_of_the_answer() -> None:
    wish = ResearchWish(frozenset({0}), ("q",))
    state = await _again(_Researcher({}, wish), _prior("one", "two"))
    assert outcome_at(state, PHASE_RESEARCH) is RoundOutcome.PARTLY


async def test_the_same_sources_are_told_in_another_way() -> None:
    # Scenario: The same sources are told in another way
    researcher = _Researcher({}, ResearchWish(summarize_again=True))
    state = await _again(researcher, _prior("one", "two"))
    assert researcher.summed == [(["one", "two"], "Quero o acordo")]
    assert outcome_at(state, PHASE_RESEARCH) is RoundOutcome.CHANGED


async def test_summaries_that_match_no_source_are_written_again() -> None:
    prior = _prior("one", "two")
    prior["research_findings"] = [{"source": "x"}] * 3
    researcher = _Researcher({})
    state = await _again(researcher, prior, 1)
    assert _titles_of_findings(state) == ["two"]


async def test_the_company_sites_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Closed(ClaimsPolicy):
        def with_own_sources(self, _read: object) -> list[dict[str, str]]:
            return []

    async def policy(*_args: object) -> ClaimsPolicy:
        return _Closed()

    monkeypatch.setattr(again, "start_claims_policy", policy)
    researcher = _Researcher({"q": ["ok-2"]}, ResearchWish(questions=("q",)))
    state = await _again(researcher, _prior("one"))
    assert outcome_at(state, PHASE_RESEARCH) is RoundOutcome.UNCHANGED
