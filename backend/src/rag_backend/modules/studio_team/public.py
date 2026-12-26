"""Public facade of the studio team bounded context."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.team_notes import TeamNotes
from rag_backend.modules.business_profile import carousel_company_key
from rag_backend.modules.studio_team.bootstrap import studio_team


async def carousel_notes(session: AsyncSession, carousel: CarouselProject) -> TeamNotes:
    """How the carousel's own company asked its team to work."""
    return await studio_team(session, carousel_company_key(carousel)).notes()


__all__ = ["carousel_notes"]
