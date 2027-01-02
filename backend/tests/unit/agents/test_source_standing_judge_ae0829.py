"""The judge of a company's research says who publishes each page.

Gherkin: tests/features/official_sources_ae0829.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest
from langchain_core.messages import AIMessage

from rag_backend.agents.research_judge import ResearchJudge
from rag_backend.domain.models.research_judgement import (
    Home,
    ResearchToJudge,
    SourceFit,
)

pytestmark = pytest.mark.unit

_HOME = Home(country="Brazil", language="Brazilian Portuguese")
_SOURCES = [{"title": name, "content": "texto"} for name in ("a", "b", "c", "d")]
_BUSINESS = "Loja Exemplo: roupas e presentes"


async def _fit(
    answer: dict[str, object], business: str = _BUSINESS, home: Home | None = _HOME
) -> tuple[SourceFit, str]:
    llm = AsyncMock()
    llm.ainvoke.return_value = AIMessage(content=json.dumps(answer))
    fit = await ResearchJudge(llm).fit(
        ResearchToJudge(
            topic="troca", brief="b", sources=_SOURCES, home=home, business=business
        )
    )
    return fit, str(llm.ainvoke.await_args_list[0].args[0])


# Scenario: The judge knows what the company does
async def test_the_judge_says_who_publishes_each_page() -> None:
    fit, prompt = await _fit({
        "about": ["S1", "S2", "S3"],
        "primary": ["S1"],
        "neutral": ["S2"],
        "rivals": ["S3"],
        "ruled": True,
        "questions": ["lei da troca"],
    })
    assert fit == SourceFit(
        about=frozenset({0, 1, 2}),
        questions=("lei da troca",),
        primary=frozenset({0}),
        neutral=frozenset({1}),
        rivals=frozenset({2}),
        is_ruled=True,
    )
    assert _BUSINESS in prompt
    assert "for people in Brazil, who read Brazilian Portuguese." in prompt


async def test_an_answer_without_the_lists_is_read() -> None:
    fit, _ = await _fit({"about": ["S1"], "ruled": "yes", "questions": []})
    assert fit == SourceFit(about=frozenset({0}))


async def test_a_company_without_a_home_has_a_judge_too() -> None:
    _, prompt = await _fit({"about": [], "questions": []}, home=None)
    assert _BUSINESS in prompt
    assert "for people in" not in prompt


# Scenario: The personal studio stays as it is
async def test_a_person_is_judged_with_the_released_prompt() -> None:
    _, prompt = await _fit({"about": [], "questions": []}, business="")
    assert '"rivals"' not in prompt
    assert "for people in Brazil" in prompt
