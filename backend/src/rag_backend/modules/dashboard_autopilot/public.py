"""Public facade of the dashboard autopilot bounded context."""

from __future__ import annotations

from dataclasses import replace

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_company_key
from rag_backend.modules.dashboard_autopilot.application.drive import AutopilotDrive
from rag_backend.modules.dashboard_autopilot.bootstrap import (
    autopilot_control,
    picture_starts,
)
from rag_backend.modules.dashboard_autopilot.constants import (
    SCAN_INTERVAL_SECONDS,
    Drive,
    PictureStart,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    PictureStartView,
    Turn,
    picture_start_of,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.carousels import (
    SqlCarousels,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.desk import (
    DashboardAutopilotConfig,
    SqlDesks,
)
from rag_backend.modules.studio_companies import may_use_autopilot


async def dashboard_autopilot_pass(config: DashboardAutopilotConfig) -> int:
    """Decide every step that waits for an automatic approval; how many were given.

    First the texts whose pictures start by themselves, then the switched on carousels.
    """
    approved = 0
    for drive in (Drive.PICTURES, Drive.AUTOPILOT):
        desks = SqlDesks(replace(config, drive=drive))
        approved += await AutopilotDrive(desks, drive).run_once()
    return approved


async def start_pictures_by_itself(
    session: AsyncSession, project_id: str, user_id: str
) -> None:
    """Let the pictures start once the texts pass the checks; the caller commits.

    Asked again after a stop, the checks are read once more.
    """
    await picture_starts(session).turn(project_id, Turn(is_on=True, user_id=user_id))


async def read_picture_start(
    session: AsyncSession, project_id: str
) -> PictureStartView:
    """How the pictures of a carousel whose texts are reviewed start.

    A carousel with the autopilot on needs no mark of its own.
    """
    step = await SqlCarousels(session).step(project_id)
    if step is None:
        return PictureStartView(start=PictureStart.ASKED)
    shown = picture_start_of(await picture_starts(session).read(project_id), step)
    if shown.start is not PictureStart.ASKED:
        return shown
    return picture_start_of(
        await autopilot_control(session).switches.read(project_id), step
    )


async def follow_studio_default(
    session: AsyncSession, carousel: CarouselProject, user_id: str
) -> None:
    """Turn the autopilot on for a new carousel when its own studio asked for that.

    A company the owner does not allow it starts every carousel without it.
    """
    if not await may_use_autopilot(session):
        return
    await autopilot_control(session).follow_default(
        str(carousel.id), carousel_company_key(carousel), user_id
    )


__all__ = [
    "SCAN_INTERVAL_SECONDS",
    "DashboardAutopilotConfig",
    "PictureStart",
    "PictureStartView",
    "StopReason",
    "dashboard_autopilot_pass",
    "follow_studio_default",
    "read_picture_start",
    "start_pictures_by_itself",
]
