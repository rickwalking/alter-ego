"""The automatic fix shortens an over-long rewrite instead of dropping it.

Gherkin: tests/features/shorten_in_fix_ae0722.feature
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.copy_budget_fit_llm import FitRequest
from rag_backend.application.services.carousel.owner_autofix_plan import (
    AutofixContext,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    fix_slide,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    DeckContext,
    SlideFixResult,
    SlideFixSettings,
    SlideFixTools,
    SlideIssue,
    SlideShortener,
    SlideTarget,
)
from rag_backend.domain.constants.slide_fix import LOG_SLIDE_FIX_ATTEMPT
from tests.unit.application.copy_hygiene_fixtures_ae0401 import POV, prod_deck, pt

SLIDE = 4
LONG = (
    "Quando eu não digo onde parar o agente reescreve módulos inteiros do sistema "
    "que ninguém pediu para mudar"
)
SHORT = "Sem limite, o agente reescreve tudo"
BODY = "Eu escrevo o limite antes do pedido e confiro cada arquivo que o agente mudou."


@dataclass
class _Rewriter:
    answers: list[str]
    prompts: list[str] = field(default_factory=list)
    logged: list[int] = field(default_factory=list)
    logs: Sequence[object] = field(default_factory=list)

    async def rewrite(self, prompt: str) -> str:
        self.prompts.append(prompt)
        self.logged.append(
            sum(LOG_SLIDE_FIX_ATTEMPT in str(each) for each in self.logs)
        )
        return self.answers[min(len(self.prompts), len(self.answers)) - 1]


@dataclass
class _Scorer:
    texts: list[str] = field(default_factory=list)

    async def score(self, text: str) -> float:
        self.texts.append(text)
        return 73.0


@dataclass
class _Fitter:
    text: str
    requests: list[FitRequest] = field(default_factory=list)

    async def fit(self, request: FitRequest) -> dict[str, str]:
        self.requests.append(request)
        return {item.target.target_id: self.text for item in request.targets}


def _answer(heading: str) -> str:
    return json.dumps({"pt": {"heading": heading, "body": BODY}}, ensure_ascii=False)


async def _fix(tools: SlideFixTools, attempts: int = 1) -> SlideFixResult:
    deck = prod_deck()
    context = LoopContext(
        deck=DeckContext(
            records=deck,
            policy_version=POV,
            autofix=AutofixContext(policy=load_presentation_policy(POV)),
            scored=True,
        ),
        tools=tools,
        settings=SlideFixSettings(attempts=attempts),
    )
    low = SlideIssue(code="voice_score_low", message="low")
    return await fix_slide(SlideTarget(SLIDE, deck[SLIDE - 1], (low,), 40.0), context)


@pytest.mark.unit
@pytest.mark.asyncio
class TestShortenInFix:
    async def test_only_the_heading_is_shortened_and_the_slide_is_fixed(self) -> None:
        # Scenario: A rewrite with a heading that is too long is shortened
        fitter, scorer = _Fitter(SHORT), _Scorer()
        rewriter = _Rewriter([_answer(LONG)])
        shortener = SlideShortener(fitter)
        result = await _fix(
            SlideFixTools(rewriter=rewriter, scorer=scorer, shortener=shortener), 3
        )
        assert (result.fixed, len(result.attempts), result.score) == (True, 1, 73.0)
        copy = pt([result.record], 1)
        assert (copy["heading"], copy["body"]) == (SHORT, BODY)
        (request,) = fitter.requests
        assert [(i.target.slide_index, i.target.field) for i in request.targets] == [
            (SLIDE, "heading")
        ]
        (judged,) = scorer.texts
        assert SHORT in judged

    async def test_a_phrase_the_author_forbids_is_not_added(self) -> None:
        shortener = SlideShortener(_Fitter(SHORT), ("reescreve tudo",))
        tools = SlideFixTools(
            rewriter=_Rewriter([_answer(LONG)]), scorer=_Scorer(), shortener=shortener
        )
        result = await _fix(tools)
        assert not result.fixed
        assert result.attempts[0].rules_after == ("heading_too_long",)

    async def test_a_rewrite_that_fits_is_left_alone(self) -> None:
        # Scenario: A rewrite within its limits is not shortened
        fitter = _Fitter("Outro título")
        tools = SlideFixTools(
            rewriter=_Rewriter([_answer(SHORT)]),
            scorer=_Scorer(),
            shortener=SlideShortener(fitter),
        )
        result = await _fix(tools)
        assert result.fixed
        assert fitter.requests == []
        assert pt([result.record], 1)["heading"] == SHORT

    async def test_the_next_attempt_is_told_the_length(self) -> None:
        # Scenario: The next attempt knows that the last one was too long
        # Scenario: A fix can be followed while it runs
        rewriter = _Rewriter([_answer(LONG), _answer(SHORT)])
        shortener = SlideShortener(_Fitter(LONG))
        with capture_logs() as logs:
            rewriter.logs = logs
            result = await _fix(
                SlideFixTools(rewriter=rewriter, scorer=_Scorer(), shortener=shortener),
                2,
            )
        assert result.fixed
        first, second = rewriter.prompts
        assert "heading_too_long" not in first
        assert "heading_too_long" in second
        assert f"got {len(LONG)}" in second
        assert rewriter.logged == [0, 1]
        tried = [each for each in logs if each["event"] == LOG_SLIDE_FIX_ATTEMPT]
        assert [each["attempt"] for each in tried] == [1, 2]
