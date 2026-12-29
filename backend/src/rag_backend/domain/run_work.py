"""What is being done right now in a carousel's run, told by who does it.

A step tells its work as it happens. Outside a run nobody listens, and telling does
nothing, so the same code serves tests, scripts and runs.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TypeVar
from urllib.parse import urlsplit

from rag_backend.domain.constants.carousel_workflow import (
    CAROUSEL_WORKFLOW_PHASES,
    PHASE_CONTENT,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
    RUN_ACTION_COMPANY_FIX,
)

T = TypeVar("T")

WORK_READING = "reading"
WORK_SEARCHING = "searching"
WORK_SUMMING_UP = "summing_up"
WORK_PLANNING = "planning"
WORK_WRITING = "writing"
WORK_VOICE = "voice"
WORK_REWRITING = "rewriting"
WORK_CHANGING = "changing"
WORK_TELLING_APART = "telling_apart"
WORK_CHECKING = "checking"
WORK_TRANSLATING = "translating"
WORK_POSTS = "posts"


@dataclass(frozen=True)
class RunWork:
    """One thing being done, with only the facts that are known.

    ``done`` of ``total`` counts what the work is about: sources or slides.
    ``dropped`` counts sources that were not kept. ``slides`` names the slides.
    """

    act: str
    done: int | None = None
    total: int | None = None
    dropped: int | None = None
    site: str | None = None
    slides: tuple[int, ...] = ()

    def as_payload(self) -> dict[str, object]:
        """The facts that are known, as JSON."""
        facts = {
            "act": self.act,
            "done": self.done,
            "total": self.total,
            "dropped": self.dropped,
            "site": self.site,
            "slides": list(self.slides) or None,
        }
        return {name: fact for name, fact in facts.items() if fact is not None}


_REVISED_IN_PLACE = frozenset({
    PHASE_RESEARCH,
    PHASE_OUTLINE,
    PHASE_CONTENT,
    PHASE_IMAGES,
})


def phase_being_made(phase: str, action: str | None) -> str | None:
    """The step the run of an ``action`` taken at ``phase`` makes; None if unknown.

    An approval makes the next step. The design step and the final review may be sent
    back to an earlier step, so a revision there does not say which one is made.
    """
    if action == REVIEW_ACTION_APPROVE and phase in CAROUSEL_WORKFLOW_PHASES[:-1]:
        return CAROUSEL_WORKFLOW_PHASES[CAROUSEL_WORKFLOW_PHASES.index(phase) + 1]
    if action == REVIEW_ACTION_REVISE and phase in _REVISED_IN_PLACE:
        return phase
    return PHASE_CONTENT if action == RUN_ACTION_COMPANY_FIX else None


Listener = Callable[[RunWork], Awaitable[None]]

work_listener: ContextVar[Listener | None] = ContextVar("work_listener", default=None)


def site_of(address: str) -> str | None:
    """The site of a web address, as a person says it; None for anything else."""
    parts = urlsplit(address)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        return None
    return parts.hostname.removeprefix("www.")


async def tell_work(work: RunWork) -> None:
    """Tell the run's listener, when there is one, what is being done."""
    listener = work_listener.get()
    if listener is not None:
        await listener(work)


class WorkCount:
    """Tells a work again each time one of its parts is done."""

    def __init__(self, act: str, total: int) -> None:
        self._act, self._total, self._done = act, total, 0

    async def begin(self) -> None:
        """Tell that the work starts, when it has any part."""
        if self._total:
            await tell_work(RunWork(self._act, done=0, total=self._total))

    async def after(self, part: Callable[[], Awaitable[T]]) -> T:
        """Do one part, then tell how many are done."""
        result = await part()
        self._done += 1
        await tell_work(RunWork(self._act, done=self._done, total=self._total))
        return result


__all__ = [
    "WORK_CHANGING",
    "WORK_CHECKING",
    "WORK_PLANNING",
    "WORK_POSTS",
    "WORK_READING",
    "WORK_REWRITING",
    "WORK_SEARCHING",
    "WORK_SUMMING_UP",
    "WORK_TELLING_APART",
    "WORK_TRANSLATING",
    "WORK_VOICE",
    "WORK_WRITING",
    "Listener",
    "RunWork",
    "WorkCount",
    "phase_being_made",
    "site_of",
    "tell_work",
    "work_listener",
]
