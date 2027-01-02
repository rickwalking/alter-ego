"""``/business-profile/documents``: the documents of the company at work.

A company's people with the role that creates carousels may send, list and remove them,
and so may an administrator who works in the company. Nobody can read a file back: only
its name and size are shown. The owner's own studio keeps its documents under
``/documents``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Request, UploadFile, status

from rag_backend.api.dependencies.auth import require_editor_or_admin
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.modules.studio_companies.api.dependencies import CompanyWork
from rag_backend.modules.studio_companies.api.document_schemas import (
    CompanyDocumentResponse,
    CompanyDocumentsResponse,
)
from rag_backend.modules.studio_companies.constants import (
    DOCUMENT_TITLE_CHARS,
    MOST_DOCUMENT_BYTES,
    PATH_COMPANY_DOCUMENT,
    PATH_COMPANY_DOCUMENTS,
    RATE_LIMIT_DOCUMENTS,
    STUDIO_COMPANIES_TAG,
)
from rag_backend.modules.studio_companies.documents import (
    add_document,
    ensure_room,
    remove_document,
)
from rag_backend.modules.studio_companies.infrastructure.document_reading import (
    SentFile,
    read_document,
)
from rag_backend.modules.studio_companies.infrastructure.document_rows import (
    documents_of,
)

router = APIRouter(
    tags=[STUDIO_COMPANIES_TAG], dependencies=[Depends(require_editor_or_admin)]
)
Work = Annotated[CompanyWork, Depends()]


@dataclass(frozen=True)
class _Sent:
    """The file of the form, and the name a person gave it."""

    file: UploadFile
    title: Annotated[str, Form(max_length=DOCUMENT_TITLE_CHARS)] = ""

    async def read(self) -> SentFile:
        """At most one byte more than fits, which is enough to refuse it."""
        raw = await self.file.read(MOST_DOCUMENT_BYTES + 1)
        return SentFile(self.file.filename or "", raw, self.title)


@router.get(PATH_COMPANY_DOCUMENTS, summary="The documents of the company")
async def list_company_documents(work: Work) -> CompanyDocumentsResponse:
    """The newest first, with how many and how large they may be."""
    return CompanyDocumentsResponse.of(await documents_of(work.session, work.company))


@router.post(
    PATH_COMPANY_DOCUMENTS,
    status_code=status.HTTP_201_CREATED,
    summary="Send a document of the company",
    responses={
        409: {"description": "The company has all it may have"},
        413: {"description": "The file is too large"},
        415: {"description": "Not a PDF or a text file, whatever its name says"},
        422: {"description": "It is too long, or no text can be read in it"},
    },
)
@limiter.limit(RATE_LIMIT_DOCUMENTS)
async def send_company_document(
    request: Request, sent: Annotated[_Sent, Depends()], work: Work
) -> CompanyDocumentResponse:
    """Its text counts for carousels researched from now on. The file is not kept."""
    del request
    await ensure_room(work.session, work.company)
    read = await read_document(await sent.read())
    made = await add_document(work.session, work.company, read)
    await work.session.commit()
    return CompanyDocumentResponse.of(made)


@router.delete(
    PATH_COMPANY_DOCUMENT,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a document of the company",
    responses={404: {"description": "The company has no such document"}},
)
async def remove_company_document(document_id: UUID, work: Work) -> None:
    """Its text is deleted; carousels made before keep what they say."""
    await remove_document(work.session, work.company, document_id)
    await work.session.commit()


__all__ = ["router"]
