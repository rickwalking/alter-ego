"""Turn the file somebody sent into text, or say why it cannot be used.

What a file is, its content says; the name only has to agree. The file itself is never
stored: what a carousel needs is the text.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from rag_backend.modules.studio_companies.constants import (
    DOCUMENT_KINDS,
    DOCUMENT_TITLE_CHARS,
    KIND_PDF,
    MOST_DOCUMENT_BYTES,
    MOST_DOCUMENT_CHARACTERS,
    MOST_DOCUMENT_PAGES,
    MOST_READING_SECONDS,
)
from rag_backend.modules.studio_companies.domain.errors import (
    DocumentKindError,
    DocumentTooLargeError,
    DocumentTooLongError,
    DocumentUnreadableError,
    DocumentWithoutTextError,
)
from rag_backend.modules.studio_companies.infrastructure import pdf_text

_PDF_START = b"%PDF-"
_TEXT = "utf-8-sig"
_NO_NAME = "Documento"
_ODD = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\ufeff]")
_UNSAFE_IN_TITLE = re.compile(r"[\"{}\\<>()\[\]|\s]+")
_MANY_BLANK_LINES = re.compile(r"\n\s*\n\s*")
_WORD = re.compile(r"\w{2,}")
_AT_ONCE = 2
_reading = asyncio.Semaphore(_AT_ONCE)


@dataclass(frozen=True)
class SentFile:
    """A file as it came, with the name a person gave the document."""

    name: str
    raw: bytes
    title: str = ""

    @property
    def shown_title(self) -> str:
        """The name of the document on one line, without signs a prompt may misread."""
        given = self.title.strip() or Path(self.name).stem
        plain = _UNSAFE_IN_TITLE.sub(" ", _ODD.sub(" ", given)).strip()
        return plain[:DOCUMENT_TITLE_CHARS].strip() or _NO_NAME


@dataclass(frozen=True)
class ReadDocument:
    """What is stored of a document."""

    title: str
    kind: str
    text: str
    pages: int | None = None


def _kind(file: SentFile) -> str:
    """The kind of the file, when its name and its content agree."""
    kind = DOCUMENT_KINDS.get(Path(file.name).suffix.lower())
    if kind is None or file.raw.startswith(_PDF_START) != (kind == KIND_PDF):
        raise DocumentKindError
    return kind


def _plain(raw: bytes) -> str:
    """The words of a text file; anything that is not text is refused."""
    if b"\x00" in raw:
        raise DocumentKindError
    try:
        return raw.decode(_TEXT)
    except UnicodeDecodeError as error:
        raise DocumentKindError from error


async def _answer(raw: bytes) -> bytes:
    """What the process that reads a PDF says; it is stopped when time is up."""
    limits = (MOST_DOCUMENT_PAGES, MOST_DOCUMENT_CHARACTERS, MOST_READING_SECONDS)
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        str(pdf_text.__file__),
        *map(str, limits),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env={},
    )
    try:
        async with asyncio.timeout(MOST_READING_SECONDS):
            out, _ = await process.communicate(raw)
    except TimeoutError as error:
        raise DocumentUnreadableError from error
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    return out


async def _pdf(raw: bytes) -> tuple[str, int]:
    async with _reading:
        out = await _answer(raw)
    try:
        answer = json.loads(out)
    except ValueError as error:
        raise DocumentUnreadableError from error
    refused = answer.get("refused")
    if refused == pdf_text.TOO_LONG:
        raise DocumentTooLongError
    if refused is not None:
        raise DocumentUnreadableError
    return str(answer["text"]), int(answer["pages"])


def _cleaned(text: str) -> str:
    """The text without signs nobody sees, which a database or a model trips over."""
    whole = text.encode("utf-8", "ignore").decode("utf-8").replace("\r\n", "\n")
    return _MANY_BLANK_LINES.sub("\n\n", _ODD.sub(" ", whole)).strip()


async def read_document(file: SentFile) -> ReadDocument:
    """The text of ``file``; a ``DocumentRefusedError`` says what is wrong."""
    if len(file.raw) > MOST_DOCUMENT_BYTES:
        raise DocumentTooLargeError
    kind = _kind(file)
    pages = None
    if kind == KIND_PDF:
        text, pages = await _pdf(file.raw)
    else:
        text = _plain(file.raw)
    text = _cleaned(text)
    if len(text) > MOST_DOCUMENT_CHARACTERS:
        raise DocumentTooLongError
    if _WORD.search(text) is None:
        raise DocumentWithoutTextError
    return ReadDocument(file.shown_title, kind, text, pages)


__all__ = ["ReadDocument", "SentFile", "read_document"]
