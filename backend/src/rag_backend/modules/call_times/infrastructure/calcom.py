"""Reads the open times of a public Cal.com event.

The endpoint needs no key. The request holds the user name and the event of the
public booking page and a range of days, and nothing about the visitor.
"""

from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime, timedelta

import httpx
from pydantic import AwareDatetime, TypeAdapter
from typing_extensions import TypedDict

from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.call_times.constants import (
    CACHE_SECONDS,
    DAYS_AHEAD,
    LOG_LOOKUP_FAILED,
    MAX_TIMES,
    PARAM_END,
    PARAM_EVENT,
    PARAM_START,
    PARAM_USER,
    SLOTS_URL,
    SLOTS_VERSION,
    SLOTS_VERSION_HEADER,
    TIMEOUT_SECONDS,
)
from rag_backend.modules.call_times.domain.models import SchedulerEvent

logger = get_logger()


class _Slot(TypedDict):
    start: AwareDatetime


class _Slots(TypedDict):
    """The answer of Cal.com: the open times of each day."""

    data: dict[str, list[_Slot]]


_ANSWER = TypeAdapter(_Slots)


def _utc_text(moment: datetime) -> str:
    """The moment as Cal.com writes it, for example 2026-12-28T12:00:00.000Z."""
    text = moment.astimezone(UTC).isoformat(timespec="milliseconds")
    return text.replace("+00:00", "Z")


class CalcomOpenTimes:
    """The open times of one event, read at most once per ``CACHE_SECONDS``.

    A failed or empty read is remembered for the same time, so a slow Cal.com
    delays one answer and not every answer.
    """

    def __init__(self, event: SchedulerEvent) -> None:
        self._event = event
        self._lock = asyncio.Lock()
        self._starts: tuple[str, ...] = ()
        self._fresh_until = float("-inf")

    async def starts(self) -> tuple[str, ...]:
        """The next open times, from the cache while it is fresh."""
        async with self._lock:
            if time.monotonic() >= self._fresh_until:
                self._starts = await self._read_or_nothing()
                self._fresh_until = time.monotonic() + CACHE_SECONDS
            return self._starts

    async def _read_or_nothing(self) -> tuple[str, ...]:
        """The open times, or none when Cal.com is late or gives no usable answer."""
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                return await self._read()
        except (httpx.HTTPError, TimeoutError, ValueError) as error:
            logger.warning(LOG_LOOKUP_FAILED, error_type=type(error).__name__)
            return ()

    async def _read(self) -> tuple[str, ...]:
        today = datetime.now(UTC).date()
        params = {
            PARAM_EVENT: self._event.slug,
            PARAM_USER: self._event.username,
            PARAM_START: today.isoformat(),
            PARAM_END: (today + timedelta(days=DAYS_AHEAD)).isoformat(),
        }
        async with httpx.AsyncClient(
            timeout=TIMEOUT_SECONDS, trust_env=False
        ) as client:
            response = await client.get(
                SLOTS_URL,
                params=params,
                headers={SLOTS_VERSION_HEADER: SLOTS_VERSION},
            )
        response.raise_for_status()
        slots = _ANSWER.validate_json(response.content)
        moments = sorted(
            slot["start"] for day in slots["data"].values() for slot in day
        )
        return tuple(_utc_text(moment) for moment in moments[:MAX_TIMES])
