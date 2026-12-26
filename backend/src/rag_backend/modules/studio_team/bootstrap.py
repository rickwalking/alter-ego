"""Composition root of the studio team module."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.studio_team.application.team import StudioTeam
from rag_backend.modules.studio_team.infrastructure.agent_rows import SqlChangedAgents


def studio_team(session: AsyncSession, company_key: str) -> StudioTeam:
    """The team of one studio."""
    return StudioTeam(SqlChangedAgents(session, company_key))


__all__ = ["studio_team"]
