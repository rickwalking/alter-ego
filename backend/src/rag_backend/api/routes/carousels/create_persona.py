"""The persona a new carousel is stored with."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.company_persona import company_persona_id
from rag_backend.api.schemas import CarouselProjectCreate
from rag_backend.modules.business_profile import chosen_profile

from .editorial_workflow_routes_validate import load_persona

_PERSONA_FIELD = "persona_id"


async def create_persona_id(
    session: AsyncSession, request: CarouselProjectCreate
) -> str | None:
    """The chosen persona (404 when unknown or another company's), else its own.

    A profile without a persona of its own stores none, and so does an explicit null.
    """
    if request.persona_id is not None:
        persona = await load_persona(
            session, str(request.persona_id), chosen_profile().key
        )
        return str(persona.id) if persona is not None else None
    if _PERSONA_FIELD in request.model_fields_set:
        return None
    return await company_persona_id(session)


__all__ = ["create_persona_id"]
