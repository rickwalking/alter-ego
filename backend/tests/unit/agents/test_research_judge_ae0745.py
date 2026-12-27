"""The researcher reads its sources and a person's feedback.

Gherkin: tests/features/feedback_rounds_ae0745.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_editorial_orchestrator import (
    CarouselEditorialOrchestrator,
)
from rag_backend.agents.research_judge import ResearchJudge
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_REQUEST = ResearchToJudge(
    topic="Meta paga jornais",
    brief="Quanto e por quê",
    sources=[
        {"title": "Acordo", "content": "A Meta paga jornais", "url": "https://a.com/1"},
        {"title": "Crianças", "content": "x" * 2000, "url": ""},
    ],
    wish="Nenhuma fala do meu tema",
)


def _llm(answer: object) -> AsyncMock:
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content=json.dumps(answer))
    return llm


def _prompt(llm: AsyncMock) -> str:
    return str(llm.ainvoke.call_args_list[0].args[0][0].content)


async def test_the_sources_about_the_topic_are_named() -> None:
    llm = _llm({
        "about": ["[S1]", "S9"],
        "questions": ['"Meta" publishers deal', "a", "a", "b", "c", 4, " "],
    })
    fit = await ResearchJudge(llm).fit(_REQUEST)
    assert fit == SourceFit(frozenset({0}), ("Meta publishers deal", "a", "b"))
    prompt = _prompt(llm)
    assert "[S1] Acordo | a.com | A Meta paga jornais" in prompt
    assert "<wish>\nNenhuma fala do meu tema\n</wish>" in prompt
    assert "x" * 700 in prompt
    assert "x" * 701 not in prompt


async def test_a_wish_is_read_as_what_to_do() -> None:
    # Scenario: What a person wrote is not sent to the search engine
    llm = _llm({"remove": ["S2"], "questions": ["meta news deal"], "said": None})
    wish = await ResearchJudge(llm).read_wish(_REQUEST)
    assert wish == ResearchWish(frozenset({1}), ("meta news deal",))
    assert "<feedback>\nNenhuma fala do meu tema\n</feedback>" in _prompt(llm)


async def test_a_question_back_is_kept() -> None:
    llm = _llm({"said": "O que falta?", "summarize_again": True})
    wish = await ResearchJudge(llm).read_wish(_REQUEST)
    assert wish == ResearchWish(summarize_again=True, said="O que falta?")


@pytest.mark.parametrize("answer", [[], {"about": "S1"}, "texto"])
async def test_a_broken_answer_is_refused(answer: object) -> None:
    with pytest.raises((ValueError, TypeError), match=ERR_INVALID_JSON):
        await ResearchJudge(_llm(answer)).fit(_REQUEST)


async def test_the_engine_asks_its_researcher() -> None:
    engine = CarouselEditorialOrchestrator(MagicMock())
    engine._research_judge = MagicMock(
        fit=AsyncMock(return_value="fit"), read_wish=AsyncMock(return_value="wish")
    )
    assert await engine.judge_sources(_REQUEST) == "fit"
    assert await engine.read_research_wish(_REQUEST) == "wish"
