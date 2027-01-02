"""What a sent file really is, and its text.

Gherkin: tests/features/company_knowledge_ae0817.feature
"""

from __future__ import annotations

import asyncio
import io
import json
import resource
import sys
from types import SimpleNamespace

import pytest

from rag_backend.modules.studio_companies.domain.errors import (
    DocumentKindError,
    DocumentRefusedError,
    DocumentTooLargeError,
    DocumentTooLongError,
    DocumentUnreadableError,
    DocumentWithoutTextError,
)
from rag_backend.modules.studio_companies.infrastructure import (
    document_reading,
    pdf_text,
)
from rag_backend.modules.studio_companies.infrastructure.document_reading import (
    SentFile,
    read_document,
)
from tests.support.documents import locked_pdf, pdf

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


async def _refused(name: str, raw: bytes) -> type[DocumentRefusedError]:
    with pytest.raises(DocumentRefusedError) as refused:
        await read_document(SentFile(name, raw))
    return refused.type


async def test_a_pdf_and_its_pages() -> None:
    read = await read_document(SentFile("Manual da Loja.pdf", pdf("Troca", "Prazo")))
    assert (read.title, read.kind, read.pages) == ("Manual da Loja", "pdf", 2)
    assert read.text == "Troca\n\nPrazo"


@pytest.mark.parametrize(
    ("name", "kind"), [("a.txt", "txt"), ("a.MD", "md"), ("a.markdown", "md")]
)
async def test_text_files(name: str, kind: str) -> None:
    raw = b"\xef\xbb\xbfPre\xc3\xa7o\r\n\r\n \r\n\r\nPrazo\x07\xe2\x80\x8b de 7 dias"
    read = await read_document(SentFile(name, raw, "  Nossa\ttabela <b>(2026) "))
    assert (read.kind, read.pages) == (kind, None)
    assert read.text == "Preço\n\nPrazo   de 7 dias"
    assert read.title == "Nossa tabela b 2026"


@pytest.mark.parametrize(
    ("name", "title"), [("()", "Documento"), ("x" * 200, "x" * 120)]
)
async def test_a_name_is_always_there_and_never_too_long(name: str, title: str) -> None:
    assert SentFile("a.txt", b"", name).shown_title == title


# Scenario: What a file really is
@pytest.mark.parametrize(
    ("name", "raw"),
    [
        ("a.docx", b"PK\x03\x04"),
        ("a", b"texto"),
        ("a.pdf", b"texto de verdade"),
        ("a.txt", pdf("Troca")),
        ("a.txt", b"texto\x00com zeros"),
        ("a.md", b"\xff\xfe\x00"),
        ("a.txt", "preço".encode("latin-1")),
    ],
)
async def test_another_kind_is_refused(name: str, raw: bytes) -> None:
    assert await _refused(name, raw) is DocumentKindError


# Scenario: A PDF that cannot be used
@pytest.mark.parametrize(
    ("raw", "why"),
    [
        (b"%PDF-1.7 quebrado", DocumentUnreadableError),
        (locked_pdf(), DocumentUnreadableError),
        (pdf(""), DocumentWithoutTextError),
    ],
)
async def test_a_pdf_without_usable_text(
    raw: bytes, why: type[DocumentRefusedError]
) -> None:
    assert await _refused("a.pdf", raw) is why


# Scenario: A PDF that cannot be used
async def test_a_slow_reading_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    started = []
    create = asyncio.create_subprocess_exec

    async def sleeping(*_args: str, **options: int) -> asyncio.subprocess.Process:
        code = "import time; time.sleep(60)"
        started.append(await create(sys.executable, "-c", code, **options))
        return started[0]

    monkeypatch.setattr(document_reading, "MOST_READING_SECONDS", 0.2)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", sleeping)
    assert await _refused("a.pdf", pdf("Troca")) is DocumentUnreadableError
    assert started[0].returncode is not None


async def test_the_reader_is_given_no_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    given: dict[str, object] = {}

    async def noted(*_args: str, **options: object) -> SimpleNamespace:
        given.update(options)

        async def communicate(_raw: bytes) -> tuple[bytes, None]:
            return b"", None

        return SimpleNamespace(communicate=communicate, returncode=0)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", noted)
    assert await _refused("a.pdf", pdf("Troca")) is DocumentUnreadableError
    assert given["env"] == {}


# Scenario: Limits
async def test_too_large_and_too_long(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(document_reading, "MOST_DOCUMENT_PAGES", 2)
    monkeypatch.setattr(document_reading, "MOST_DOCUMENT_CHARACTERS", 20)
    assert (await read_document(SentFile("a.pdf", pdf("a b", "troca")))).pages == 2
    assert await _refused("a.pdf", pdf("um", "dois", "tres")) is DocumentTooLongError
    assert await _refused("a.pdf", pdf("x" * 21)) is DocumentTooLongError
    assert (await read_document(SentFile("a.txt", b"x" * 20))).text == "x" * 20
    assert await _refused("a.txt", b"x" * 21) is DocumentTooLongError
    monkeypatch.setattr(document_reading, "MOST_DOCUMENT_BYTES", 5)
    assert await _refused("a.txt", b"troca!") is DocumentTooLargeError


async def test_words_are_needed() -> None:
    assert await _refused("a.txt", b" - \n . ") is DocumentWithoutTextError


@pytest.mark.parametrize(
    ("raw", "most", "answer"),
    [
        (pdf("Troca", ""), (2, 99), {"pages": 2, "text": "Troca"}),
        (pdf("Troca", "b"), (1, 99), {"refused": "too_long"}),
        (pdf("Troca"), (2, 4), {"refused": "too_long"}),
        (locked_pdf(), (2, 99), {"refused": "unreadable"}),
        (b"nada", (2, 99), {"refused": "unreadable"}),
    ],
)
async def test_the_answer_of_the_reader(
    monkeypatch: pytest.MonkeyPatch,
    raw: bytes,
    most: tuple[int, int],
    answer: dict[str, object],
) -> None:
    limits: list[object] = []
    out = io.StringIO()
    monkeypatch.setattr(resource, "setrlimit", lambda *each: limits.append(each))
    monkeypatch.setattr(pdf_text.logging, "disable", lambda _level: None)
    monkeypatch.setattr(sys, "argv", ["pdf_text", *map(str, most), "7"])
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(raw)))
    monkeypatch.setattr(sys, "stdout", out)
    pdf_text.main()
    assert json.loads(out.getvalue()) == answer
    memory = (pdf_text.MEMORY_BYTES, pdf_text.MEMORY_BYTES)
    assert limits == [(resource.RLIMIT_AS, memory), (resource.RLIMIT_CPU, (7, 7))]
