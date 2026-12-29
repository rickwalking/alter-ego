"""What a company may use, and what is refused once it is used up."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field

from rag_backend.modules.studio_companies.constants import (
    ERR_CAROUSELS_PER_DAY,
    ERR_CAROUSELS_PER_MONTH,
    ERR_IMAGES_PER_DAY,
    ERR_REQUESTS_PER_DAY,
    LIMIT_TIMEZONE,
)

_MOST = 10_000
Amount = Annotated[int, Field(ge=0, le=_MOST)]


class Used(StrEnum):
    """What is counted."""

    CAROUSELS = "carousels"
    CAROUSELS_IN_MONTH = "carousels_month"
    IMAGES = "images"
    REQUESTS = "requests"


REFUSALS = {
    Used.CAROUSELS: ERR_CAROUSELS_PER_DAY,
    Used.CAROUSELS_IN_MONTH: ERR_CAROUSELS_PER_MONTH,
    Used.IMAGES: ERR_IMAGES_PER_DAY,
    Used.REQUESTS: ERR_REQUESTS_PER_DAY,
}


class Limits(BaseModel):
    """The limits of one company, or of all together; None is no limit."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    carousels_per_day: Amount | None = None
    carousels_per_month: Amount | None = None
    images_per_day: Amount | None = None
    requests_per_day: Amount | None = None
    people: Amount | None = None
    autopilot: bool = True
    paused: bool = False

    def of(self, what: Used) -> int | None:
        """How many of ``what`` there may be."""
        return {
            Used.CAROUSELS: self.carousels_per_day,
            Used.CAROUSELS_IN_MONTH: self.carousels_per_month,
            Used.IMAGES: self.images_per_day,
            Used.REQUESTS: self.requests_per_day,
        }[what]


TOGETHER = Limits(carousels_per_day=15, images_per_day=60)
"""The ceiling of every company together until the owner changes it."""


def listed_limits(carousels_per_day: int) -> Limits:
    """The limits of a listed company that nobody set any for."""
    return Limits(
        carousels_per_day=carousels_per_day, images_per_day=20, requests_per_day=100
    )


@dataclass(frozen=True)
class Period:
    """The day and the month something is counted in, where the companies are."""

    day: date

    @classmethod
    def at(cls, moment: datetime) -> Period:
        """The period ``moment`` belongs to."""
        return cls(moment.astimezone(ZoneInfo(LIMIT_TIMEZONE)).date())

    def start(self, what: Used) -> date:
        """The first day that counts for ``what``."""
        return self.day.replace(day=1) if what is Used.CAROUSELS_IN_MONTH else self.day


__all__ = [
    "REFUSALS",
    "TOGETHER",
    "Amount",
    "Limits",
    "Period",
    "Used",
    "listed_limits",
]
