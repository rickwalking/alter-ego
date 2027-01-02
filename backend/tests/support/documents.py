"""Documents as people send them, and the PDFs of the tests."""

from __future__ import annotations

from io import BytesIO
from uuid import UUID

from httpx import AsyncClient, Response
from pypdf import PdfWriter

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.studio_companies.documents import add_document
from rag_backend.modules.studio_companies.infrastructure.document_reading import (
    SentFile,
    read_document,
)

DOCUMENTS = "/api/business-profile/documents"


def pdf(*pages: str) -> bytes:
    """A PDF that shows one line of plain text on each page."""
    count = len(pages)
    kids = " ".join(f"{4 + 2 * each} 0 R" for each in range(count))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {count} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for number, words in enumerate(pages):
        drawn = f"BT /F1 12 Tf 40 700 Td ({words}) Tj ET" if words else ""
        objects += [
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources"
            f" << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * number} 0 R >>",
            f"<< /Length {len(drawn)} >>\nstream\n{drawn}\nendstream",
        ]
    out, places = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        places.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1")
    table = "".join(f"{place:010d} 00000 n \n" for place in places)
    size = len(objects) + 1
    tail = (
        f"xref\n0 {size}\n0000000000 65535 f \n{table}"
        f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{len(out)}\n%%EOF\n"
    )
    return out + tail.encode("latin-1")


def locked_pdf() -> bytes:
    """A PDF that opens only with a password."""
    writer = PdfWriter(clone_from=BytesIO(pdf("segredo")))
    writer.encrypt("abre", algorithm="RC4-128")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


async def send(
    client: AsyncClient, headers: dict[str, str], file: tuple[str, bytes], **form: str
) -> Response:
    """Send a file the way the page does."""
    name, raw = file
    return await client.post(
        DOCUMENTS, files={"file": (name, raw)}, data=form, headers=headers
    )


async def keep(company: str, title: str, text: str) -> UUID:
    """Store a document of the company without a request."""
    read = await read_document(SentFile("a.txt", text.encode(), title))
    async with get_session_maker()() as session:
        made = await add_document(session, company, read)
        await session.commit()
        return UUID(made.id)


__all__ = ["DOCUMENTS", "keep", "locked_pdf", "pdf", "send"]
