"""Answers of the endpoints of a company's documents."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel

from rag_backend.modules.studio_companies.constants import (
    BYTES_IN_MEGABYTE,
    MOST_DOCUMENT_BYTES,
    MOST_DOCUMENT_PAGES,
    MOST_DOCUMENTS_KEPT,
)
from rag_backend.modules.studio_companies.infrastructure.document_rows import (
    ListedDocument,
)


class CompanyDocumentResponse(BaseModel):
    """One document, without its text. It is stored only when it can be used."""

    id: str
    title: str
    kind: str
    pages: int | None
    characters: int
    state: Literal["ready"] = "ready"
    created_at: datetime

    @classmethod
    def of(cls, document: ListedDocument) -> Self:
        """What the company's people see of it."""
        return cls(**vars(document))


class DocumentLimitsResponse(BaseModel):
    """How many documents a company may have, and how large each may be."""

    documents: int = MOST_DOCUMENTS_KEPT
    megabytes: int = MOST_DOCUMENT_BYTES // BYTES_IN_MEGABYTE
    pages: int = MOST_DOCUMENT_PAGES


class CompanyDocumentsResponse(BaseModel):
    """The documents of the company and its limits."""

    items: list[CompanyDocumentResponse]
    total: int
    limits: DocumentLimitsResponse

    @classmethod
    def of(cls, documents: Sequence[ListedDocument]) -> Self:
        """The whole list."""
        items = [CompanyDocumentResponse.of(each) for each in documents]
        return cls(items=items, total=len(items), limits=DocumentLimitsResponse())


__all__ = ["CompanyDocumentResponse", "CompanyDocumentsResponse"]
