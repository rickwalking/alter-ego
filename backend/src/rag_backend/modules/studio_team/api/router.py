"""``/studio-team``: who does each step of the studio's carousels.

The studio is always the one the request works as. No body or path names a company.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.auth import (
    require_authenticated_user,
    require_editor_or_admin,
)
from rag_backend.domain.models.team_notes import StudioRole
from rag_backend.infrastructure.database.config import get_session
from rag_backend.modules.business_profile import chosen_profile
from rag_backend.modules.studio_team.api.schemas import (
    StudioAgentResponse,
    StudioAgentUpdate,
)
from rag_backend.modules.studio_team.bootstrap import studio_team
from rag_backend.modules.studio_team.constants import (
    PATH_STUDIO_TEAM,
    PATH_STUDIO_TEAM_ROLE,
    STUDIO_TEAM_TAG,
)
from rag_backend.modules.studio_team.domain.models import (
    StudioAgent,
    TakesNoInstructionsError,
)

router = APIRouter(
    tags=[STUDIO_TEAM_TAG], dependencies=[Depends(require_authenticated_user)]
)

Session = Annotated[AsyncSession, Depends(get_session)]


@router.get(PATH_STUDIO_TEAM, summary="List who does each step of a carousel")
async def list_studio_team(session: Session) -> list[StudioAgentResponse]:
    """The six members, in the order of the steps."""
    members = await studio_team(session, chosen_profile().key).members()
    return [StudioAgentResponse.of(member) for member in members]


@router.put(
    PATH_STUDIO_TEAM_ROLE,
    dependencies=[Depends(require_editor_or_admin)],
    summary="Rename a member of the team or tell them how to work",
)
async def change_studio_agent(
    role: StudioRole, body: StudioAgentUpdate, session: Session
) -> StudioAgentResponse:
    """Store the member; it is read again at the next step of each carousel."""
    try:
        agent = StudioAgent(
            role=role, name=body.name, way_of_working=body.way_of_working
        )
    except TakesNoInstructionsError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    await studio_team(session, chosen_profile().key).change(agent)
    await session.commit()
    return StudioAgentResponse.of(agent)


__all__ = ["router"]
