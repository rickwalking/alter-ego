"""Read and write the documents of a company.

Every statement names the company, so a document of another one is never there. The ORM
is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.studio_companies.domain.passages import StoredText


@dataclass(frozen=True)
class ListedDocument:
    """A document as a list shows it, without its text."""

    id: str
    title: str
    kind: str
    pages: int | None
    characters: int
    created_at: datetime


async def documents_of(session: AsyncSession, key: str) -> list[ListedDocument]:
    """The documents of the company, the newest first."""
    from rag_backend.infrastructure.database.models import CompanyDocumentModel as Row

    rows = await session.execute(
        select(Row.id, Row.title, Row.kind, Row.pages, Row.characters, Row.created_at)
        .where(Row.company_key == key)
        .order_by(Row.created_at.desc(), Row.id)
    )
    return [ListedDocument(*row) for row in rows]


async def count_documents(session: AsyncSession, key: str) -> int:
    """How many the company has."""
    from rag_backend.infrastructure.database.models import CompanyDocumentModel as Row

    found = await session.scalar(
        select(func.count()).select_from(Row).where(Row.company_key == key)
    )
    return found or 0


async def texts_of(session: AsyncSession, key: str) -> list[StoredText]:
    """The whole text of each document of the company, the oldest first."""
    from rag_backend.infrastructure.database.models import CompanyDocumentModel as Row

    rows = await session.execute(
        select(Row.title, Row.text)
        .where(Row.company_key == key)
        .order_by(Row.created_at, Row.id)
    )
    return [StoredText(*row) for row in rows]


async def delete_document(session: AsyncSession, key: str, document_id: str) -> bool:
    """Delete the document and its text; false when the company has no such one."""
    from rag_backend.infrastructure.database.models import CompanyDocumentModel as Row

    gone = await session.scalar(
        delete(Row)
        .where(Row.id == document_id, Row.company_key == key)
        .returning(Row.id)
    )
    return gone is not None


__all__ = [
    "ListedDocument",
    "count_documents",
    "delete_document",
    "documents_of",
    "texts_of",
]
