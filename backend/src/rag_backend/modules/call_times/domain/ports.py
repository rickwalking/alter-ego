"""Ports of the open call times."""

from __future__ import annotations

from typing import Protocol


class OpenTimes(Protocol):
    """Reads the open times of the scheduler event."""

    async def starts(self) -> tuple[str, ...]:
        """The next open times (UTC, ISO 8601); empty when there are none to show."""
        ...
