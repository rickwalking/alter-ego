"""What a company's own documents say about the subject of one of its carousels."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.domain.company_documents import document_source
from rag_backend.modules.studio_companies import Wanted, company_passages


async def documents_about(
    db: AsyncSession | None, policy: ClaimsPolicy, wanted: Wanted
) -> list[dict[str, str]]:
    """The documents the carousel may use as sources, each with what was found in it."""
    if db is None or policy.company is None:
        return []
    found = await company_passages(db, policy.company, wanted)
    return [document_source(each.title, each.passages) for each in found]


__all__ = ["documents_about"]
