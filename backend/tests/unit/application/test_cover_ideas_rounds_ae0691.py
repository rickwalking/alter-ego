"""The concurrent calls behind "Mais ideias".

Feature: "Mais ideias" has time to answer
(tests/features/cover_prompt_ideas_time_ae0691.feature). The LLM is scripted.
"""

from __future__ import annotations

import asyncio
import json
import time
from contextlib import nullcontext
from dataclasses import dataclass, field

import pytest

from rag_backend.application.services.carousel.cover_ideas_rounds import (
    IdeasLimits,
    collect_ideas,
)
from rag_backend.application.services.carousel.cover_prompt_ideas_service import (
    CoverIdeasPorts,
    CoverIdeasRequest,
    CoverPromptIdeasError,
    CoverPromptIdeasService,
)
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_prompt_ideas import (
    IDEA_ATTEMPTS,
    IDEAS_TIMEOUT_SECONDS,
    IDEAS_TOTAL_SECONDS,
    IDEAS_WAIT_FOR_ALL_SECONDS,
    IdeaLocale,
)

_EDGE_PROXY_SECONDS = 100
_NEVER = 60.0
_LIMITS = IdeasLimits(call_seconds=5.0, wait_for_all_seconds=0.05, total_seconds=6.0)


def _answer(*ideas: object) -> str:
    return json.dumps({"ideas": list(ideas)})


def _two(call: int) -> tuple[str, str]:
    return f"Ideia um da chamada {call}", f"Ideia dois da chamada {call}"


@dataclass
class _Calls:
    """Scripted answers per call: ``(delay, answer)`` in order, the last repeats."""

    script: dict[int, list[tuple[float, str]]]
    asked: list[int] = field(default_factory=list)
    cancelled: list[int] = field(default_factory=list)
    running: int = 0
    most_running: int = 0

    async def ask(self, call: int, _seconds: float) -> str:
        steps = self.script[call]
        delay, answer = steps[min(self.asked.count(call), len(steps) - 1)]
        self.asked.append(call)
        self.running += 1
        self.most_running = max(self.most_running, self.running)
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            self.cancelled.append(call)
            raise
        finally:
            self.running -= 1
        return answer


async def test_three_calls_run_together_and_keep_their_order() -> None:
    """Scenario: Three concurrent calls give six ideas."""
    calls = _Calls({
        0: [(0.02, _answer(*_two(0)))],
        1: [(0.0, _answer(*_two(1)))],
        2: [(0.01, _answer(*_two(2)))],
    })

    ideas = await collect_ideas(3, calls.ask, _LIMITS)

    assert ideas == [*_two(0), *_two(1), *_two(2)]
    assert calls.most_running == 3
    assert calls.asked == [0, 1, 2]


async def test_a_failed_call_keeps_the_others() -> None:
    """Scenario: A failed call keeps the ideas of the others."""
    calls = _Calls({
        0: [(0.0, "")],
        1: [(0.0, _answer(*_two(1)))],
        2: [(0.0, _answer(*_two(2)))],
    })

    assert await collect_ideas(3, calls.ask, _LIMITS) == [*_two(1), *_two(2)]
    assert len(calls.asked) == 3


async def test_a_late_call_is_cancelled_once_there_are_enough() -> None:
    """Scenario: A late call is not waited for once there are enough ideas."""
    calls = _Calls({
        0: [(0.0, _answer(*_two(0)))],
        1: [(_NEVER, "")],
        2: [(0.0, _answer(*_two(2)))],
    })
    started = time.monotonic()

    ideas = await collect_ideas(3, calls.ask, _LIMITS)

    assert ideas == [*_two(0), *_two(2)]
    assert calls.cancelled == [1]
    assert calls.running == 0
    assert time.monotonic() - started >= _LIMITS.wait_for_all_seconds


async def test_too_few_ideas_wait_for_the_next_answer() -> None:
    """Scenario: Too few ideas before the waiting time is over."""
    calls = _Calls({
        0: [(0.0, _answer(*_two(0)))],
        1: [(0.15, _answer(*_two(1)))],
        2: [(_NEVER, "")],
    })

    assert await collect_ideas(3, calls.ask, _LIMITS) == [*_two(0), *_two(1)]
    assert calls.asked == [0, 1, 2]


async def test_only_the_calls_without_ideas_are_asked_again() -> None:
    """Scenario: The calls without ideas are asked once more."""
    calls = _Calls({
        0: [(0.0, _answer(*_two(0)))],
        1: [(0.0, "not json"), (0.0, _answer(*_two(1)))],
        2: [(0.0, "")],
    })

    assert await collect_ideas(3, calls.ask, _LIMITS) == [*_two(0), *_two(1)]
    assert calls.asked == [0, 1, 2, 1, 2]


async def test_calls_that_only_repeat_each_other_are_all_asked_again() -> None:
    """Scenario: Repeats between calls are dropped."""
    calls = _Calls({
        0: [(0.0, _answer(*_two(0))), (0.0, _answer(*_two(3)))],
        1: [(0.0, _answer(*_two(0)))],
    })

    assert await collect_ideas(2, calls.ask, _LIMITS) == [*_two(0), *_two(3)]
    assert calls.asked == [0, 1, 0, 1]


async def test_a_repeated_place_and_pose_is_kept_once() -> None:
    """Scenario: Repeats between calls are dropped."""

    def _idea(place: str, prompt: str) -> dict[str, str]:
        return {"location": place, "pose": "walking", "prompt": prompt}

    calls = _Calls({
        0: [(0.0, _answer(_idea("Rooftop", "Rooftop at dusk, wide shot"), _two(0)[0]))],
        1: [(0.0, _answer(_idea("rooftop ", "Another rooftop walk"), _two(1)[0]))],
    })

    assert await collect_ideas(2, calls.ask, _LIMITS) == [
        "Rooftop at dusk, wide shot",
        _two(0)[0],
        _two(1)[0],
    ]


async def test_nothing_usable_ends_within_the_total_time() -> None:
    """Scenario: The whole request is bounded."""
    calls = _Calls({0: [(_NEVER, "")], 1: [(_NEVER, "")]})
    limits = IdeasLimits(
        call_seconds=_NEVER, wait_for_all_seconds=0.01, total_seconds=0.1
    )
    started = time.monotonic()

    assert await collect_ideas(2, calls.ask, limits) == []

    assert time.monotonic() - started < 2
    assert calls.asked == [0, 1]
    assert sorted(calls.cancelled) == [0, 1]


async def test_the_second_round_gets_only_the_time_left() -> None:
    """Scenario: The whole request is bounded."""
    seconds: list[float] = []

    async def _ask(_call: int, limit: float) -> str:
        seconds.append(limit)
        await asyncio.sleep(0.05)
        return ""

    limits = IdeasLimits(call_seconds=1.0, wait_for_all_seconds=0.01, total_seconds=1.0)

    assert await collect_ideas(1, _ask, limits) == []
    assert len(seconds) == IDEA_ATTEMPTS
    assert seconds[1] < seconds[0] <= 1.0


async def test_a_cancelled_request_cancels_its_calls() -> None:
    """Scenario: The whole request is bounded."""
    calls = _Calls({0: [(_NEVER, "")], 1: [(_NEVER, "")]})
    request = asyncio.create_task(collect_ideas(2, calls.ask, _LIMITS))
    await asyncio.sleep(0.02)

    request.cancel()
    with pytest.raises(asyncio.CancelledError):
        await request

    assert sorted(calls.cancelled) == [0, 1]


def test_the_limits_stay_below_the_edge_proxy() -> None:
    """Scenario: The whole request is bounded."""
    assert IDEAS_WAIT_FOR_ALL_SECONDS == 30.0
    assert IDEAS_WAIT_FOR_ALL_SECONDS < IDEAS_TIMEOUT_SECONDS == 45.0
    assert IDEAS_TIMEOUT_SECONDS < IDEAS_TOTAL_SECONDS == 75.0
    assert IDEAS_TOTAL_SECONDS < _EDGE_PROXY_SECONDS


def _service(llm: _PromptLLM) -> CoverPromptIdeasService:
    return CoverPromptIdeasService(
        CoverIdeasPorts(
            llm=llm,
            render_prompt=lambda _topic, _palette, _locale: "0",
            more_prompts=(
                lambda _topic, _palette, _locale: "1",
                lambda _topic, _palette, _locale: "2",
            ),
            trace=lambda _user: nullcontext(),
        )
    )


class _PromptLLM:
    """Answers by prompt; an unknown prompt raises."""

    def __init__(self, answers: dict[str, str]) -> None:
        self._answers = answers
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self._answers[prompt]


_REQUEST = CoverIdeasRequest(
    topic="IA no trabalho", palette=None, locale=IdeaLocale.PT, user_id="u-1"
)


async def test_the_service_asks_every_prompt() -> None:
    """Scenario: A failed call keeps the ideas of the others."""
    llm = _PromptLLM({"0": _answer(*_two(0)), "2": _answer(*_two(2))})

    assert await _service(llm).suggest(_REQUEST) == [*_two(0), *_two(2)]
    assert llm.prompts == ["0", "1", "2"]


async def test_the_service_gives_up_after_two_rounds() -> None:
    """Scenario: The whole request is bounded."""
    llm = _PromptLLM({})

    with pytest.raises(CoverPromptIdeasError):
        await _service(llm).suggest(_REQUEST)
    assert llm.prompts == ["0", "1", "2"] * 2


async def test_a_scene_asks_the_first_prompt_only_one_call_at_a_time() -> None:
    """Scenario: The scene of an automatic cover stays."""
    llm = _PromptLLM({"0": _answer(*_two(0))})

    assert await _service(llm).scene(_REQUEST, SceneRules()) is None
    assert llm.prompts == ["0", "0"]
