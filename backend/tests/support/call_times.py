"""Open call times for tests, without Cal.com."""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_backend.modules.call_times import CallTimesLookup, scheduler_event

SCHEDULER_URL = "https://cal.com/someone/intro"
STARTS = ("2026-12-28T12:00:00.000Z", "2026-12-28T12:30:00.000Z")


@dataclass
class FixedTimes:
    """Always the same open times; counts how often they are read."""

    open_times: tuple[str, ...] = STARTS
    reads: list[int] = field(default_factory=list)

    async def starts(self) -> tuple[str, ...]:
        """The fixed times."""
        self.reads.append(1)
        return self.open_times


def fixed_lookup(open_times: tuple[str, ...] = STARTS) -> CallTimesLookup:
    """A lookup of the example event with these open times."""
    event = scheduler_event(SCHEDULER_URL)
    assert event is not None
    return CallTimesLookup(event=event, times=FixedTimes(open_times))
