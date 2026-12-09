"""Schemas for scheduling an Instagram publish from the publish page."""

from datetime import date, datetime

from pydantic import AwareDatetime, BaseModel


class InstagramScheduleRequest(BaseModel):
    """The publish time; it must carry its UTC offset."""

    scheduled_at: AwareDatetime


class InstagramScheduleResponse(BaseModel):
    """The time the carousel is now scheduled for (UTC)."""

    scheduled_at: datetime


class InstagramSlotResponse(BaseModel):
    """One recommended time: UTC instant, Brasília ``HH:MM`` and the reason."""

    at: datetime
    time: str
    reason: str


class InstagramSlotDayResponse(BaseModel):
    """One picker day, starred when it is among the best, with its times."""

    day: date
    label: str
    starred: bool
    times: list[InstagramSlotResponse]


class InstagramSlotsResponse(BaseModel):
    """The schedule picker's days."""

    days: list[InstagramSlotDayResponse]
