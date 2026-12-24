"""The owner's notice of a monthly cover limit: its once-only key and its text."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

from rag_backend.modules.autopilot.constants import DAILY_CAP_TIMEZONE
from rag_backend.modules.autopilot.cover_constants import (
    COVER_LIMIT_DAY_FORMAT,
    COVER_LIMIT_MONTH_FORMAT,
    COVER_LIMIT_NOTICE_KEY,
    COVER_LIMIT_OWNER_CHARS,
    COVER_LIMIT_TIME_FORMAT,
    TEXT_COVER_LIMIT_ATTEMPTS,
    TEXT_COVER_LIMIT_GENERATED,
    TEXT_COVER_LIMIT_RENEWAL,
)

_LONGEST_MONTH = timedelta(days=31)


@dataclass(frozen=True, kw_only=True)
class CoverLimitRefusal:
    """An automatic cover a monthly limit refused at ``moment``.

    ``counts_attempts`` is True for the attempt ceiling (failures included).
    """

    owner_id: str
    limit: int
    counts_attempts: bool
    moment: datetime


class CoverLimitNotifier(Protocol):
    """Tells the owner about a refusal, once a month; never raises."""

    async def refused(self, refusal: CoverLimitRefusal) -> None: ...


class CoverLimitClaims(Protocol):
    """Who may send a month's notice, across processes and restarts."""

    async def claim(self, key: str, moment: datetime) -> bool:
        """Commit the claim; False when the key is already claimed."""
        ...

    async def release(self, key: str) -> None:
        """Drop the claim of a message that was certainly not delivered."""
        ...


class CoverLimitMessenger(Protocol):
    """Sends the text to the owner; raises when it was not accepted."""

    async def send(self, text: str) -> None: ...


def cover_limit_key(refusal: CoverLimitRefusal) -> str:
    """One key per owner and UTC calendar month."""
    owner = hashlib.sha256(refusal.owner_id.encode()).hexdigest()
    return COVER_LIMIT_NOTICE_KEY.format(
        month=refusal.moment.astimezone(UTC).strftime(COVER_LIMIT_MONTH_FORMAT),
        owner=owner[:COVER_LIMIT_OWNER_CHARS],
    )


def cover_limit_text(refusal: CoverLimitRefusal) -> str:
    """The limit, when it renews (Brasilia time) and what happens until then."""
    renewal = _renewal(refusal.moment).astimezone(ZoneInfo(DAILY_CAP_TIMEZONE))
    template = (
        TEXT_COVER_LIMIT_ATTEMPTS
        if refusal.counts_attempts
        else TEXT_COVER_LIMIT_GENERATED
    )
    return template.format(
        limit=refusal.limit,
        renewal=TEXT_COVER_LIMIT_RENEWAL.format(
            day=renewal.strftime(COVER_LIMIT_DAY_FORMAT),
            time=renewal.strftime(COVER_LIMIT_TIME_FORMAT),
        ),
    )


def _renewal(moment: datetime) -> datetime:
    """The first instant of the next UTC calendar month."""
    first = moment.astimezone(UTC).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    return (first + _LONGEST_MONTH).replace(day=1)


__all__ = [
    "CoverLimitClaims",
    "CoverLimitMessenger",
    "CoverLimitNotifier",
    "CoverLimitRefusal",
    "cover_limit_key",
    "cover_limit_text",
]
