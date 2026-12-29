"""Freeze the public identity of a persona on a new carousel."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.author_identity import AuthorIdentity, author_identity
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from rag_backend.modules.business_profile import carousel_profile


async def stamp_author(session: AsyncSession, project: CarouselProject) -> None:
    """Keep on ``project`` how its persona signs.

    The studio's own persona signs as the studio until it has an identity of its own.
    Any other persona never does, even when it has not filled anything in.
    """
    if not project.persona_id or project.author_identity is not None:
        return
    persona = await session.get(PersonaProfileModel, str(project.persona_id))
    if persona is None:
        return
    signs = author_identity(persona.public_identity) or AuthorIdentity()
    studio = carousel_profile(project).identity.persona_name
    is_own = persona.name.strip().lower() == studio.strip().lower()
    if is_own and signs.is_empty:
        return
    project.author_identity = signs.model_copy(
        update={"owns_studio": is_own}
    ).model_dump()


__all__ = ["stamp_author"]
