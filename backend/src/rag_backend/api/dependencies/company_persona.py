"""The persona a carousel gets when nobody chose one."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.business_profile import chosen_profile, ensure_company_rows
from rag_backend.modules.editorial.public import PovInputsAcl

_NOT_CONFIGURED = ""


async def company_persona_id(session: AsyncSession) -> str | None:
    """The chosen company's own persona; None for a profile that declares none."""
    profile = chosen_profile()
    if profile.persona is None:
        return None
    await ensure_company_rows(session)
    name = profile.identity.persona_name
    return await PovInputsAcl(session).resolve_persona_id(_NOT_CONFIGURED, name)


__all__ = ["company_persona_id"]
