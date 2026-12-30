"""Count what the people of a company use, and refuse what goes over its limits.

What they make is paid from the deployment owner's model accounts. An administrator who
works in a company is not counted, and neither is the owner's own studio.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.business_profile import (
    chosen_company_key,
    is_studio_key,
    works_as_member,
)
from rag_backend.modules.studio_companies.constants import (
    ALL_COMPANIES,
    ERR_ALL_COMPANIES,
)
from rag_backend.modules.studio_companies.domain.errors import (
    AutopilotNotAllowedError,
    LimitReachedError,
)
from rag_backend.modules.studio_companies.domain.limits import (
    REFUSALS,
    TOGETHER,
    Limits,
    Period,
    Used,
    listed_limits,
)
from rag_backend.modules.studio_companies.infrastructure.rows import stored_limits
from rag_backend.modules.studio_companies.infrastructure.usage import (
    Places,
    count_one,
)


def limits_unless_set(key: str) -> Limits:
    """The limits of a company, or of all together, that nobody set any for."""
    if key == ALL_COMPANIES:
        return TOGETHER
    listed = listed_limits(get_settings().company_daily_carousel_limit)
    return listed.model_copy(update={"autopilot": not is_studio_key(key)})


async def company_limits(session: AsyncSession, key: str) -> Limits:
    """What the company may use."""
    return (await stored_limits(session, [key])).get(key) or limits_unless_set(key)


async def _take(session: AsyncSession, key: str, wanted: tuple[Used, ...]) -> None:
    period = Period.at(datetime.now(UTC))
    stored = await stored_limits(session, [key, ALL_COMPANIES])
    for owner in (key, ALL_COMPANIES):
        limits = stored.get(owner) or limits_unless_set(owner)
        for what in wanted:
            most = limits.of(what)
            places = Places(owner, what, period.start(what), most)
            if await count_one(session, places):
                continue
            code = ERR_ALL_COMPANIES if owner == ALL_COMPANIES else REFUSALS[what]
            raise LimitReachedError(code, most or 0)


def _counted_company() -> str | None:
    return chosen_company_key() if works_as_member() else None


async def take_carousel(session: AsyncSession) -> None:
    """Count the carousel a company's person is about to create; the caller commits.

    Raises ``LimitReachedError`` when none is left today or this month.
    """
    key = _counted_company()
    if key is not None:
        await _take(session, key, (Used.CAROUSELS, Used.CAROUSELS_IN_MONTH))


async def take_request(session: AsyncSession) -> None:
    """Count one change asked of the team; the caller commits."""
    key = _counted_company()
    if key is not None:
        await _take(session, key, (Used.REQUESTS,))


async def take_picture_request(session: AsyncSession) -> None:
    """Count a picture asked of the team, which is a request too; the caller commits."""
    key = _counted_company()
    if key is not None:
        await _take(session, key, (Used.REQUESTS, Used.IMAGES))


async def ensure_autopilot(session: AsyncSession) -> None:
    """Raise ``AutopilotNotAllowedError`` unless the owner allowed the company it."""
    key = _counted_company()
    if key is not None and not (await company_limits(session, key)).autopilot:
        raise AutopilotNotAllowedError


async def may_use_autopilot(session: AsyncSession) -> bool:
    """Whether the person may turn the autopilot on."""
    key = _counted_company()
    return key is None or (await company_limits(session, key)).autopilot


__all__ = [
    "company_limits",
    "ensure_autopilot",
    "limits_unless_set",
    "may_use_autopilot",
    "take_carousel",
    "take_picture_request",
    "take_request",
]
