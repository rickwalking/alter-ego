"""Read the text of one PDF in a process of its own.

A file made to hurt its reader ends here: the process has no secrets, little memory and
little time, and it is stopped when it takes too long. It is run by its path, so it
imports nothing of the application.
"""

from __future__ import annotations

import io
import json
import logging
import resource
import sys

MEMORY_BYTES = 512 * 1024 * 1024
TOO_LONG = "too_long"
UNREADABLE = "unreadable"


def read_pdf(raw: bytes, most_pages: int, most_characters: int) -> dict[str, object]:
    """``pages`` and ``text``, or ``refused`` with the reason."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    if reader.is_encrypted and not reader.decrypt(""):
        return {"refused": UNREADABLE}
    pages = len(reader.pages)
    if pages > most_pages:
        return {"refused": TOO_LONG}
    texts: list[str] = []
    for page in reader.pages:
        texts.append(page.extract_text() or "")
        if sum(map(len, texts)) > most_characters:
            return {"refused": TOO_LONG}
    return {"pages": pages, "text": "\n\n".join(filter(str.strip, texts))}


def main() -> None:
    """Read the file from the input and write the answer as JSON."""
    most_pages, most_characters, seconds = (int(each) for each in sys.argv[1:4])
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))
    logging.disable(logging.CRITICAL)
    try:
        answer = read_pdf(sys.stdin.buffer.read(), most_pages, most_characters)
    except Exception:
        answer = {"refused": UNREADABLE}
    sys.stdout.write(json.dumps(answer))


if __name__ == "__main__":
    main()


__all__ = ["TOO_LONG", "UNREADABLE", "read_pdf"]
