"""Who may run at the same time when the worker has more than one place."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Seat:
    """What a job in progress occupies."""

    company: str
    automatic: bool


def may_sit(seat: Seat, taken: Collection[Seat]) -> bool:
    """One job per company, and one automatic job in all.

    The second rule keeps a place free for work that a person waits for.
    """
    return not any(
        other.company == seat.company or (other.automatic and seat.automatic)
        for other in taken
    )


__all__ = ["Seat", "may_sit"]
