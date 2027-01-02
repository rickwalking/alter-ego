"""Openings within the limits of a hook, and research told where its readers live.

Gherkin: tests/features/research_and_texts_ae0827.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.hook_answers import (
    ERR_HOOKS_TOO_LONG,
    fits_a_hook,
    within_limits,
)
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.agents.research_judge import ResearchJudge
from rag_backend.domain.models.pov_prompts import RadarHookRequest
from rag_backend.domain.models.research_judgement import Home, ResearchToJudge

pytestmark = pytest.mark.unit

_WORDY = "Quebrou o braço e o trabalho parou. Quem paga as contas?"
_LONG = "Indenizações extraordinariamente demoradas: responsabilidade contratual"
_SHORT = ("Quem paga as contas?", "O INSS paga?", "E a reserva?")
_REQUEST = RadarHookRequest(topic="t", audience="a", brief="b", sources=["fonte"])
_HOME = Home(country="Brazil", language="Brazilian Portuguese")


def _llm(*answers: object) -> AsyncMock:
    llm = AsyncMock()
    llm.ainvoke.side_effect = [MagicMock(content=json.dumps(each)) for each in answers]
    return llm


def _offer(*texts: str) -> dict[str, object]:
    return {"candidates": [{"text": text} for text in texts]}


def _said(llm: AsyncMock, call: int) -> str:
    return str(llm.ainvoke.call_args_list[call].args[0][-1].content)


def test_the_limits_are_those_of_the_page() -> None:
    assert (len(_WORDY.split()), len(_WORDY)) == (11, 56)
    assert not fits_a_hook(_WORDY)
    assert len(_LONG) > 60
    assert not fits_a_hook(_LONG)
    assert fits_a_hook(" ".join(["a"] * 10))
    assert fits_a_hook("a" * 60)
    assert not fits_a_hook("a" * 61)


# Scenario: Only openings within the limits are offered
async def test_long_openings_are_left_out() -> None:
    llm = _llm(_offer(_WORDY, *_SHORT, _LONG))
    assert await OutlineAgent(llm).radar_hook_candidates(_REQUEST) == list(_SHORT)
    assert llm.ainvoke.call_count == 1


# Scenario: Openings that are too long are shortened
async def test_too_few_openings_are_sent_back_once() -> None:
    llm = _llm(_offer(_WORDY, _SHORT[0]), _offer(_SHORT[1], _LONG))
    found = await OutlineAgent(llm).radar_hook_candidates(_REQUEST)
    assert found == [_SHORT[0], _SHORT[1]]
    repair = _said(llm, 1)
    assert f"- {_WORDY}" in repair
    assert f"- {_SHORT[0]}" not in repair
    assert "no máximo 10 palavras e 60 caracteres" in repair


async def test_few_openings_that_all_fit_are_enough() -> None:
    llm = _llm(_offer(_SHORT[0]))
    assert await OutlineAgent(llm).radar_hook_candidates(_REQUEST) == [_SHORT[0]]


# Scenario: No opening fits
async def test_openings_that_never_fit_are_not_offered() -> None:
    llm = _llm(*[_offer(_WORDY)] * 3)
    assert await OutlineAgent(llm).radar_hook_candidates(_REQUEST) == []
    assert llm.ainvoke.call_count == 3


async def test_a_sentence_sent_back_has_its_own_code() -> None:
    with pytest.raises(ValueError, match=ERR_HOOKS_TOO_LONG):
        within_limits(lambda _raw: [_WORDY])("")


def _judged(home: Home | None) -> ResearchToJudge:
    return ResearchToJudge(
        topic="seguro", brief="b", sources=[{"title": "x"}], wish="mais", home=home
    )


# Scenario: The searches of a company are in the language of its readers
async def test_a_company_asks_in_the_language_of_its_readers() -> None:
    answer = {"about": [], "remove": [], "questions": ["seguro lei"]}
    llm = _llm(answer, answer)
    judge = ResearchJudge(llm)
    await judge.fit(_judged(_HOME))
    await judge.read_wish(_judged(_HOME))
    for call in (0, 1):
        prompt = _said(llm, call)
        assert "for people in Brazil, who read Brazilian Portuguese." in prompt
        assert "in English" not in prompt


# Scenario: The personal studio reads the whole world
async def test_without_a_home_the_released_prompts_are_used() -> None:
    answer = {"about": [], "remove": [], "questions": []}
    llm = _llm(answer, answer)
    judge = ResearchJudge(llm)
    await judge.fit(_judged(None))
    await judge.read_wish(_judged(None))
    assert "At least one in English and" in _said(llm, 0)
    assert "one in English when the subject is not local" in _said(llm, 1)
