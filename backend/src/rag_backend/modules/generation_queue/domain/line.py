"""The order in which waiting generation work runs: one line per company.

Companies take turns, starting with the one served longest ago. Inside a company,
owner recovery comes first, then steps a person approved, then automatic work, each
in arrival order. A job that may not run yet stands behind its company's ready jobs,
so it does not use up the company's turn.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from rag_backend.modules.generation_queue.constants import (
    LINE_FIRST_PLACE,
    ORDINARY_PRIORITY,
    PAYLOAD_LINE,
)

_NEVER = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True, kw_only=True)
class WaitingJob:
    """One job handed to the queue and not running."""

    run_id: UUID
    job_id: int
    company: str
    line: int = 0
    priority: int = ORDINARY_PRIORITY
    by_person: bool = False
    ready: bool = True


def fair_order(
    jobs: Sequence[WaitingJob], served: Mapping[str, datetime]
) -> tuple[WaitingJob, ...]:
    """Every job in running order; ``served`` is when each company last had work."""
    lines: dict[str, list[WaitingJob]] = {}
    for job in sorted(jobs, key=_place_in_company):
        lines.setdefault(job.company, []).append(job)
    turns = sorted(
        lines, key=lambda name: (served.get(name, _NEVER), _oldest(lines[name]))
    )
    longest = max((len(line) for line in lines.values()), default=0)
    return tuple(
        lines[name][turn]
        for turn in range(longest)
        for name in turns
        if turn < len(lines[name])
    )


def line_numbers(ordered: Sequence[WaitingJob]) -> dict[WaitingJob, int]:
    """The number of each job; the highest runs first.

    The last job gets the lowest number, so a job leaving the front moves nobody.
    """
    last = LINE_FIRST_PLACE + len(ordered) - 1
    return {job: last - index for index, job in enumerate(ordered)}


def line_of(payload: Mapping[str, object]) -> int:
    """The stored line number; 0 for work the dispatcher has not placed yet."""
    value = payload.get(PAYLOAD_LINE, 0)
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value


def _place_in_company(job: WaitingJob) -> tuple[bool, int, bool, int]:
    return (not job.ready, -job.priority, not job.by_person, job.job_id)


def _oldest(line: Sequence[WaitingJob]) -> int:
    return min(job.job_id for job in line)


__all__ = ["WaitingJob", "fair_order", "line_numbers", "line_of"]
