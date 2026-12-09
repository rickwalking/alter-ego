"""The publish page's schedule picker: the Telegram picker's days and times. Pure."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from rag_backend.modules.autopilot.domain.recommend import (
    RecommendQuery,
    picker_days,
    reason_text,
    top_times,
)
from rag_backend.modules.autopilot.domain.schedule import day_label, schedule_zone
from rag_backend.modules.autopilot.schedule_constants import LOCAL_TIME_FORMAT


@dataclass(frozen=True, kw_only=True)
class SiteSlot:
    """One recommended time (UTC), its local ``HH:MM`` and why it is offered."""

    at: datetime
    time: str
    reason: str


@dataclass(frozen=True, kw_only=True)
class SiteSlotDay:
    """One picker day: its label, whether it is among the best, and its times."""

    day: date
    label: str
    starred: bool
    times: tuple[SiteSlot, ...]


def site_slot_days(query: RecommendQuery) -> tuple[SiteSlotDay, ...]:
    """The picker's seven days, each with its recommended times, best first."""
    return tuple(
        SiteSlotDay(
            day=option.day,
            label=day_label(option.day),
            starred=option.starred,
            times=tuple(
                SiteSlot(
                    at=slot.at,
                    time=slot.at.astimezone(schedule_zone()).strftime(
                        LOCAL_TIME_FORMAT
                    ),
                    reason=reason_text(slot),
                )
                for slot in top_times(query, option.day)
            ),
        )
        for option in picker_days(query)
    )


__all__ = ["SiteSlot", "SiteSlotDay", "site_slot_days"]
