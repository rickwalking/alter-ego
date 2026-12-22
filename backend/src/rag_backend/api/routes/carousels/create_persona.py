"""The persona a new carousel is stored with."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.schemas import CarouselProjectCreate
from rag_backend.modules.business_profile import deployed_profile
from rag_backend.modules.editorial.public import PovInputsAcl

from .editorial_workflow_routes_validate import load_persona

_PERSONA_FIELD = "persona_id"
_NOT_CONFIGURED = ""


async def create_persona_id(
    session: AsyncSession, request: CarouselProjectCreate
) -> str | None:
    """The chosen persona (404 when unknown), else the company's own.

    A profile without a persona of its own stores none, and so does an explicit null.
    """
    if request.persona_id is not None:
        persona = await load_persona(session, str(request.persona_id))
        return str(persona.id) if persona is not None else None
    profile = deployed_profile()
    if _PERSONA_FIELD in request.model_fields_set or profile.persona is None:
        return None
    name = profile.identity.persona_name
    return await PovInputsAcl(session).resolve_persona_id(_NOT_CONFIGURED, name)


__all__ = ["create_persona_id"]
