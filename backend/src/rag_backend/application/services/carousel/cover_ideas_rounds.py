"""The concurrent calls behind "Mais ideias", in at most ``IDEA_ATTEMPTS`` rounds.

A round starts one call per prompt. It ends when every call has answered, or
once ``wait_for_all_seconds`` of the request have passed and ``IDEA_MIN_COUNT``
ideas are usable; calls still running are then cancelled. With too few ideas,
the calls that gave none are asked once more, in the time that is left.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass

from rag_backend.application.services.carousel.cover_ideas_parsing import (
    merge_ideas,
    parse_ideas,
)
from rag_backend.domain.constants.cover_prompt_ideas import (
    IDEA_ATTEMPTS,
    IDEA_MIN_COUNT,
    IDEAS_TIMEOUT_SECONDS,
    IDEAS_TOTAL_SECONDS,
    IDEAS_WAIT_FOR_ALL_SECONDS,
)

IdeasCall = Callable[[int, float], Awaitable[str]]


@dataclass(frozen=True, kw_only=True)
class IdeasLimits:
    """Seconds one call, the wait for every call and the whole request may take."""

    call_seconds: float = IDEAS_TIMEOUT_SECONDS
    wait_for_all_seconds: float = IDEAS_WAIT_FOR_ALL_SECONDS
    total_seconds: float = IDEAS_TOTAL_SECONDS


class _Collector:
    """The answers of one request, per call."""

    def __init__(self, count: int, ask: IdeasCall, limits: IdeasLimits) -> None:
        self._ask = ask
        self._limits = limits
        self._started = asyncio.get_running_loop().time()
        self._answers: list[list[str]] = [[] for _ in range(count)]

    def ideas(self) -> list[str]:
        """The ideas so far, in the order of the calls."""
        return merge_ideas(answer for answers in self._answers for answer in answers)

    def enough(self) -> bool:
        """True with as many ideas as an answer needs."""
        return len(self.ideas()) >= IDEA_MIN_COUNT

    def left(self, seconds: float) -> float:
        """What remains of ``seconds`` counted from the start of the request."""
        elapsed = asyncio.get_running_loop().time() - self._started
        return max(0.0, seconds - elapsed)

    def to_repeat(self) -> list[int]:
        """The calls that gave no usable idea; all of them when each gave some."""
        calls = range(len(self._answers))
        empty = [
            call
            for call in calls
            if not any(parse_ideas(answer) for answer in self._answers[call])
        ]
        return empty or list(calls)

    async def round(self, calls: Iterable[int]) -> None:
        """Ask ``calls`` together; whatever still runs at the end is cancelled."""
        tasks = {asyncio.ensure_future(self._call(call)) for call in calls}
        try:
            await self._wait(tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _wait(self, running: set[asyncio.Future[None]]) -> None:
        while running:
            enough = self.enough()
            limit = (
                self._limits.wait_for_all_seconds
                if enough
                else self._limits.total_seconds
            )
            left = self.left(limit)
            if not left:
                return
            _, running = await asyncio.wait(
                running, timeout=left, return_when=asyncio.FIRST_COMPLETED
            )

    async def _call(self, call: int) -> None:
        seconds = min(self._limits.call_seconds, self.left(self._limits.total_seconds))
        self._answers[call].append(await self._ask(call, seconds))


async def collect_ideas(count: int, ask: IdeasCall, limits: IdeasLimits) -> list[str]:
    """The distinct ideas of ``count`` concurrent calls; may be too few or none.

    ``ask`` gets the call's number and its time limit, and answers "" on failure.
    """
    collector = _Collector(count, ask, limits)
    calls = list(range(count))
    for _ in range(IDEA_ATTEMPTS):
        await collector.round(calls)
        if collector.enough() or not collector.left(limits.total_seconds):
            break
        calls = collector.to_repeat()
    return collector.ideas()


__all__ = ["IdeasCall", "IdeasLimits", "collect_ideas"]
