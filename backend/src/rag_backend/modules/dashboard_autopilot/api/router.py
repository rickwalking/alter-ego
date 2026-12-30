"""The autopilot of a carousel, and the default of a studio for new ones.

The company is the one of the carousel or of the request. No body names one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.auth import require_authenticated_user
from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_workflow_user,
)
from rag_backend.api.dependencies.roles import EditorUser
from rag_backend.domain.constants.access_control import ERR_INVALID_REQUEST
from rag_backend.infrastructure.database.config import get_session
from rag_backend.modules.business_profile import chosen_profile
from rag_backend.modules.dashboard_autopilot.api.schemas import (
    AutopilotSwitch,
    CarouselAutopilotResponse,
    StudioAutopilotResponse,
)
from rag_backend.modules.dashboard_autopilot.bootstrap import autopilot_control
from rag_backend.modules.dashboard_autopilot.constants import (
    DASHBOARD_AUTOPILOT_TAG,
    PATH_CAROUSEL_AUTOPILOT,
    PATH_STUDIO_DEFAULT,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    OwnerAutopilotError,
    Turn,
)
from rag_backend.modules.studio_companies import ensure_autopilot, may_use_autopilot

router = APIRouter(tags=[DASHBOARD_AUTOPILOT_TAG])

Session = Annotated[AsyncSession, Depends(get_session)]


@dataclass(frozen=True)
class CarouselCall:
    """One carousel the user may work on."""

    project_id: str
    user_id: str
    session: AsyncSession

    async def shown(self) -> CarouselAutopilotResponse:
        """What the switch shows now."""
        view = await autopilot_control(self.session).view(self.project_id)
        if view is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail=ERR_INVALID_REQUEST)
        return CarouselAutopilotResponse.of(view)


async def carousel_call(
    project_id: UUID, session: Session, user: EditorUser
) -> CarouselCall:
    """Refuse a carousel the user may not work on."""
    await get_carousel_project_for_workflow_user(session, project_id, user)
    return CarouselCall(str(project_id), str(user.id), session)


Call = Annotated[CarouselCall, Depends(carousel_call)]


@router.get(PATH_CAROUSEL_AUTOPILOT, summary="What the autopilot of a carousel does")
async def read_carousel_autopilot(call: Call) -> CarouselAutopilotResponse:
    """The state of the switch, with the reason when it stopped."""
    return await call.shown()


@router.put(
    PATH_CAROUSEL_AUTOPILOT,
    summary="Turn the autopilot of a carousel on or off",
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "The owner's own autopilot drives this carousel"
        }
    },
)
async def turn_carousel_autopilot(
    call: Call, body: AutopilotSwitch
) -> CarouselAutopilotResponse:
    """A step that runs now ends either way; the generation worker does the rest."""
    if body.is_on:
        await ensure_autopilot(call.session)
    turn = Turn(body.is_on, call.user_id)
    try:
        await autopilot_control(call.session).turn(call.project_id, turn)
    except OwnerAutopilotError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await call.session.commit()
    return await call.shown()


@router.get(
    PATH_STUDIO_DEFAULT,
    dependencies=[Depends(require_authenticated_user)],
    summary="Whether new carousels start with the autopilot on",
)
async def read_studio_default(session: Session) -> StudioAutopilotResponse:
    """Off until someone of the studio turns it on, where the owner allows it."""
    allowed = await may_use_autopilot(session)
    defaults = autopilot_control(session).defaults
    is_on = allowed and await defaults.is_on(chosen_profile().key)
    return StudioAutopilotResponse(is_on=is_on, is_allowed=allowed)


@router.put(
    PATH_STUDIO_DEFAULT,
    summary="Choose whether new carousels start with the autopilot on",
)
async def turn_studio_default(
    body: AutopilotSwitch, session: Session, user: EditorUser
) -> StudioAutopilotResponse:
    """Counts for the carousels made from now on, in this studio only."""
    if body.is_on:
        await ensure_autopilot(session)
    defaults = autopilot_control(session).defaults
    await defaults.turn(chosen_profile().key, Turn(body.is_on, str(user.id)))
    await session.commit()
    return await read_studio_default(session)


__all__ = ["router"]
