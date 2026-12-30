"""A correction made at the research holds for every text, and is told truly.

Gherkin: tests/features/research_corrections_ae0779.feature
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_editorial_orchestrator import (
    CarouselEditorialOrchestrator,
)
from rag_backend.agents.research_judge import ResearchJudge
from rag_backend.agents.text_revision import story_check_prompt
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    resolve_workflow_input,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.known_facts import known_facts
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.application.services.carousel.research_corrections import (
    opening_state,
)
from rag_backend.application.services.carousel.research_sources import Researched
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.models.research_judgement import (
    CORRECTION_MAX_CHARS,
    MAX_CORRECTIONS,
    ResearchToSettle,
    ResearchWish,
    SettledResearch,
    WishMet,
)
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.models.text_revision import SlideText
from rag_backend.domain.models.told_story import StoryToCheck
from rag_backend.domain.research_corrections import corrections_in, corrections_text
from rag_backend.domain.round_answer import (
    RoundOutcome,
    answer_at,
)

pytestmark = pytest.mark.unit

WRIGHT = "A autoria do avião é disputada: não escreva que só Santos Dumont o inventou."
PAIN = "Uma pontada não descarta emergência."
SAID = (
    "O tema diz que só Santos Dumont inventou o avião; os textos dirão que há disputa."
)
FINDING: dict[str, object] = {"summary": "O 14-Bis voou em 1906.", "key_points": []}
SOURCE = {"title": "Um", "content": "Texto", "url": "https://a.com/1"}
GIVEN = EditorialWorkflowStartInput(
    topic="Invenções", audience="Jovens", brief="Nove invenções", sources=[]
)


class _Researcher:
    """Reads a wish and the finished research as it is told to."""

    def __init__(
        self, last: SettledResearch | None, wish: ResearchWish | None = None
    ) -> None:
        self._last, self._wish = last, wish or ResearchWish()
        self.asked: list[ResearchToSettle] = []
        self.state: dict[str, object] = {}
        self.enrich_research_sources = AsyncMock(return_value=[])
        self.judge_sources = AsyncMock()

    async def settle_research(self, request: ResearchToSettle) -> SettledResearch:
        self.asked.append(request)
        if self._last is None:
            raise TimeoutError
        return self._last

    async def read_research_wish(self, _request: object) -> ResearchWish:
        return self._wish

    async def synthesize_research(
        self, sources: list[dict[str, str]], _note: str = ""
    ) -> list[dict[str, object]]:
        return [{"summary": f"De novo: {each['title']}"} for each in sources]

    async def update_state(self, _project_id: str, values: dict[str, object]) -> None:
        self.state = values


async def _opened(
    last: SettledResearch | None, *findings: dict[str, object]
) -> tuple[dict[str, object], dict[str, object], _Researcher]:
    researcher = _Researcher(last)
    found = (Researched([SOURCE], {"kept": 1}), list(findings))
    brief, fields = await opening_state(researcher, GIVEN, found)
    return brief, fields, researcher


async def _round(
    researcher: _Researcher, *kept: str, feedback: str | None = "Corrija isso"
) -> Mapping[str, object]:
    brief: dict[str, object] = {"topic": "T", "brief": "B", "sources": [SOURCE]}
    if kept:
        brief["corrections"] = list(kept)
    prior = {
        "current_phase": PHASE_RESEARCH,
        "brief": brief,
        "research_findings": [FINDING],
    }
    params = ResumeWorkflowInput(
        project_id="p1",
        action=REVIEW_ACTION_REVISE,
        reviewer_id="r1",
        feedback=feedback,
        structured_feedback=None if feedback else {"removed_sources": [1]},
    )
    await research_again(researcher, prior, MoreResearch.decided(params, None))
    return answer_at(researcher.state, PHASE_RESEARCH)


async def test_a_false_claim_in_the_topic_is_told_and_corrected() -> None:
    """Scenario: A false claim in the topic is told and corrected"""
    brief, fields, researcher = await _opened(
        SettledResearch((WRIGHT,), said=SAID), FINDING
    )

    assert brief == {
        "topic": "Invenções",
        "audience": "Jovens",
        "brief": "Nove invenções",
        "sources": [SOURCE],
        "corrections": [WRIGHT],
    }
    assert fields["research_findings"] == [FINDING]
    assert fields["kept"] == 1
    assert answer_at(fields, PHASE_RESEARCH)["said"] == SAID
    assert "O 14-Bis voou em 1906." in researcher.asked[0].facts
    assert researcher.asked[0].pages == (SourcePage(1, "Texto", "a.com"),)
    assert researcher.asked[0].wish == ""


@pytest.mark.parametrize("last", [SettledResearch(said="Tudo certo."), None])
async def test_a_topic_without_a_false_claim_starts_as_before(
    last: SettledResearch | None,
) -> None:
    """Scenario: A topic without a false claim starts as before"""
    brief, fields, _researcher = await _opened(last, FINDING)

    assert "corrections" not in brief
    assert fields == {"research_findings": [FINDING], "kept": 1}


async def test_a_correction_without_words_says_nothing() -> None:
    """Scenario: A false claim in the topic is told and corrected"""
    brief, fields, _researcher = await _opened(SettledResearch((WRIGHT,)), FINDING)

    assert brief["corrections"] == [WRIGHT]
    assert "round_answers" not in fields


async def test_nothing_is_read_again_without_findings() -> None:
    """Scenario: A topic without a false claim starts as before"""
    _brief, _fields, researcher = await _opened(SettledResearch((WRIGHT,)))

    assert researcher.asked == []


async def test_a_correction_of_a_person_is_kept() -> None:
    """Scenario: A correction of a person is kept"""
    researcher = _Researcher(
        SettledResearch((WRIGHT, PAIN), said="Anotei a correção."),
        ResearchWish(said="O que falta?"),
    )
    answer = await _round(researcher, WRIGHT)

    assert researcher.asked[0].earlier == (WRIGHT,)
    assert researcher.asked[0].wish == "Corrija isso"
    brief = cast(dict[str, object], researcher.state["brief"])
    assert brief["corrections"] == [WRIGHT, PAIN]
    assert brief["sources"] == [SOURCE]
    assert "research_findings" not in researcher.state
    assert (answer["outcome"], answer["said"]) == ("changed", "Anotei a correção.")


async def test_the_researcher_says_what_is_missing() -> None:
    """Scenario: The researcher says what is missing"""
    researcher = _Researcher(
        SettledResearch(met=WishMet.PART, said="Faltam as datas."),
        ResearchWish(summarize_again=True),
    )
    answer = await _round(researcher)

    assert (answer["outcome"], answer["said"]) == ("partly", "Faltam as datas.")
    assert "De novo: Um" in researcher.asked[0].facts
    assert "Texto" in [page.text for page in researcher.asked[0].pages]


async def test_an_unchanged_research_says_why() -> None:
    """Scenario: The researcher says what is missing"""
    last = SettledResearch(met=WishMet.NONE, said="Não achei a data.")
    unchanged = await _round(_Researcher(last))
    asked = await _round(_Researcher(last, ResearchWish(said="O que falta?")))

    assert (unchanged["outcome"], unchanged["said"]) == ("unchanged", last.said)
    assert (asked["outcome"], asked["said"]) == ("question", "O que falta?")


async def test_without_the_last_reading_the_round_goes_on() -> None:
    """Scenario: Without the last reading the round goes on"""
    researcher = _Researcher(None, ResearchWish(summarize_again=True))
    answer = await _round(researcher, WRIGHT)

    assert (answer["outcome"], answer["said"]) == ("changed", "")
    brief = cast(dict[str, object], researcher.state["brief"])
    assert brief["corrections"] == [WRIGHT]


async def test_a_source_clicked_away_is_not_read_as_a_wish() -> None:
    """Scenario: Without the last reading the round goes on"""
    researcher = _Researcher(SettledResearch((PAIN,)))
    answer = await _round(researcher, WRIGHT, feedback=None)

    assert researcher.asked == []
    assert answer["outcome"] == RoundOutcome.OFF_TOPIC


async def test_a_carousel_without_sources_still_says_so() -> None:
    """Scenario: A correction of a person is kept"""
    researcher = _Researcher(
        SettledResearch((PAIN,), said="Anotei."),
        ResearchWish(remove=frozenset({0})),
    )
    answer = await _round(researcher)

    assert (answer["outcome"], answer["said"]) == ("off_topic", "")
    brief = cast(dict[str, object], researcher.state["brief"])
    assert brief["corrections"] == [PAIN]


def test_every_writer_gets_the_corrections() -> None:
    """Scenario: Every writer gets the corrections"""
    brief = {"topic": "T", "brief": "Nove invenções", "corrections": [WRIGHT, 4, " "]}
    state = {"brief": brief, "research_findings": [FINDING]}

    told = resolve_workflow_input(cast(CarouselWorkflowState, state), GIVEN).brief
    assert told == f"{corrections_text(brief)}\n\nNove invenções"
    assert told.startswith("CORREÇÕES QUE VALEM ACIMA")
    assert corrections_in(brief) == (WRIGHT,)
    facts = known_facts(state)
    assert facts.index(WRIGHT) < facts.index("O 14-Bis voou em 1906.")


def test_a_carousel_without_corrections_is_written_as_before() -> None:
    """Scenario: A topic without a false claim starts as before"""
    state = {"brief": {"topic": "T", "brief": "Nove invenções"}}

    told = resolve_workflow_input(cast(CarouselWorkflowState, state), GIVEN).brief
    assert told == "Nove invenções"
    assert corrections_text(None) == corrections_text({"corrections": "x"}) == ""


def _llm(answer: object) -> AsyncMock:
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content=json.dumps(answer))
    return llm


async def test_the_last_reading_is_asked_for_and_read() -> None:
    """Scenario: The researcher says what is missing"""
    many = [f"{number} " + "x" * CORRECTION_MAX_CHARS for number in range(12)]
    llm = _llm({"corrections": [WRIGHT, WRIGHT, 3, *many], "met": "part", "said": "Oi"})
    found = await ResearchJudge(llm).settle(
        ResearchToSettle(
            topic="Tema", brief="B", facts="F", wish="Datas", earlier=(PAIN,)
        )
    )
    prompt = str(llm.ainvoke.call_args_list[0].args[0][0].content)

    assert found.corrections[0] == WRIGHT
    assert len(found.corrections) == MAX_CORRECTIONS
    assert max(map(len, found.corrections)) == CORRECTION_MAX_CHARS
    assert (found.met, found.said) == (WishMet.PART, "Oi")
    assert "<feedback>\nDatas\n</feedback>" in prompt
    assert f"<corrections>\n- {PAIN}\n</corrections>" in prompt
    assert '"none" when nothing is' in prompt


async def _asked(request: ResearchToSettle) -> str:
    """What the model reads, on one line."""
    llm = _llm({"corrections": []})
    await ResearchJudge(llm).settle(request)
    return " ".join(str(llm.ainvoke.call_args_list[0].args[0][0].content).split())


def _checked(correction: str) -> str:
    """What the check of the texts reads next to one correction, on one line."""
    facts = known_facts({"brief": {"corrections": [correction]}})
    text = SlideText(4, "pt", "body", "Costuma ter origem muscular.", 90)
    return " ".join(story_check_prompt(StoryToCheck((text,), ("T",), facts)).split())


async def test_what_a_person_forbids_wins() -> None:
    """Scenario: What a person forbids wins over an earlier correction"""
    prompt = await _asked(
        ResearchToSettle(topic="T", brief="B", facts="F", wish=PAIN, earlier=(PAIN,))
    )

    assert "Then the person wins: rewrite it without that part, or drop it." in prompt
    assert "no correction may state what another one forbids" in prompt


def test_a_text_that_does_what_is_forbidden_is_corrected() -> None:
    """Scenario: A text that does what a correction forbids is corrected"""
    prompt = _checked(PAIN)

    assert PAIN in prompt
    assert "são proibições" in prompt
    assert 'na primeira metade, antes de um "mas"' in prompt
    assert "nem o que uma delas proíbe, nem mais de leve" in prompt


async def test_an_opinion_is_argued() -> None:
    """Scenario: An opinion in the topic is argued and not corrected"""
    prompt = await _asked(ResearchToSettle(topic="Eu acho", brief="B", facts="F"))

    assert "The author signs the carousel, so it argues that opinion." in prompt
    assert "never write a correction that takes their side" in prompt
    assert "o texto que conclui o oposto se reescreve" in _checked("Defende X.")


async def test_the_first_reading_has_no_wish_to_compare() -> None:
    """Scenario: A false claim in the topic is told and corrected"""
    llm = _llm({"corrections": []})
    service = CarouselEditorialOrchestrator.__new__(CarouselEditorialOrchestrator)
    service._research_judge = ResearchJudge(llm)
    found = await service.settle_research(
        ResearchToSettle(topic="Tema", brief="B", facts="F")
    )
    prompt = str(llm.ainvoke.call_args_list[0].args[0][0].content)

    assert found == SettledResearch()
    assert "<feedback>" not in prompt
    assert "<corrections>" not in prompt
    assert '"met": always "all"' in prompt


async def test_an_answer_without_a_list_is_asked_again() -> None:
    """Scenario: Without the last reading the round goes on"""
    with pytest.raises((TypeError, ValueError)):
        await ResearchJudge(_llm({"said": "x"})).settle(
            ResearchToSettle(topic="T", brief="B", facts="F")
        )
