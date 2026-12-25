"""How many carousels the users of one company may create in a day.

Their carousels are generated with the deployment owner's paid model accounts. An
administrator who works in a company is not counted.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.business_profile.application.chosen_company import (
    chosen_company_key,
    works_as_member,
)
from rag_backend.modules.business_profile.constants import DAILY_LIMIT_TIMEZONE
from rag_backend.modules.business_profile.domain.errors import CompanyDailyLimitError
from rag_backend.modules.business_profile.infrastructure.daily_carousels import (
    DailyPlaces,
    count_one,
)


def limit_day(moment: datetime) -> date:
    """The calendar day ``moment`` counts for."""
    return moment.astimezone(ZoneInfo(DAILY_LIMIT_TIMEZONE)).date()


async def take_daily_carousel(session: AsyncSession) -> None:
    """Count the carousel a company's user is about to create; the caller commits.

    Raises ``CompanyDailyLimitError`` when the company has none left today.
    """
    key = chosen_company_key()
    if key is None or not works_as_member():
        return
    places = DailyPlaces(
        key=key,
        day=limit_day(datetime.now(UTC)),
        limit=get_settings().company_daily_carousel_limit,
    )
    if not await count_one(session, places):
        raise CompanyDailyLimitError


__all__ = ["limit_day", "take_daily_carousel"]
