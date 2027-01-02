"""The documents a company keeps, which its carousels use as sources.

Only the text is kept, in the deployment's own database, and it is searched there. The
key of the company comes from the signed-in person or from the stored carousel, never
from what a request says.
"""

from __future__ import annotations

import asyncio
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.studio_companies.constants import MOST_DOCUMENTS_KEPT
from rag_backend.modules.studio_companies.domain.errors import (
    DocumentLimitError,
    DocumentUnknownError,
)
from rag_backend.modules.studio_companies.domain.passages import (
    FoundText,
    Wanted,
    find_passages,
)
from rag_backend.modules.studio_companies.infrastructure.document_reading import (
    ReadDocument,
)
from rag_backend.modules.studio_companies.infrastructure.document_rows import (
    ListedDocument,
    count_documents,
    delete_document,
    texts_of,
)


async def ensure_room(session: AsyncSession, key: str) -> None:
    """Raise ``DocumentLimitError`` when the company has all it may have."""
    if await count_documents(session, key) >= MOST_DOCUMENTS_KEPT:
        raise DocumentLimitError


async def add_document(
    session: AsyncSession, key: str, read: ReadDocument
) -> ListedDocument:
    """Store a document of the company; the caller commits."""
    from rag_backend.infrastructure.database.models import CompanyDocumentModel

    await ensure_room(session, key)
    row = CompanyDocumentModel(
        id=str(uuid4()),
        company_key=key,
        title=read.title,
        kind=read.kind,
        pages=read.pages,
        characters=len(read.text),
        text=read.text,
    )
    session.add(row)
    await session.flush()
    await session.refresh(row)
    return ListedDocument(
        row.id, row.title, row.kind, row.pages, row.characters, row.created_at
    )


async def remove_document(session: AsyncSession, key: str, document_id: UUID) -> None:
    """Delete it with its text; the caller commits. Raises ``DocumentUnknownError``."""
    if not await delete_document(session, key, str(document_id)):
        raise DocumentUnknownError


async def company_passages(
    session: AsyncSession, key: str, wanted: Wanted
) -> tuple[FoundText, ...]:
    """What the documents of the company ``key`` say about ``wanted``."""
    documents = await texts_of(session, key)
    if not documents:
        return ()
    return await asyncio.to_thread(find_passages, documents, wanted)


__all__ = ["add_document", "company_passages", "ensure_room", "remove_document"]
