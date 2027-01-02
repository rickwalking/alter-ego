"""The file that shows the insurer's approval, checked before it is stored.

What a file is, its content says, never its name. Nothing here or later reads what it
says: it is kept for a person to open.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePosixPath

from PIL import Image

from rag_backend.modules.company_channels.constants import (
    ERR_PROOF_KIND,
    ERR_PROOF_MISSING,
    ERR_PROOF_TOO_LARGE,
    MOST_PROOF_BYTES,
    PROOF_NAME_CHARS,
)
from rag_backend.modules.company_channels.domain.errors import (
    ProofKindError,
    ProofRefusedError,
    ProofTooLargeError,
)

_PDF, _PNG, _JPEG = "application/pdf", "image/png", "image/jpeg"
_STARTS = ((b"%PDF-", _PDF), (b"\x89PNG\r\n\x1a\n", _PNG), (b"\xff\xd8\xff", _JPEG))
_ENDINGS = {_PDF: ".pdf", _PNG: ".png", _JPEG: ".jpg"}
_PDF_END = b"%%EOF"
_NO_NAME = "aprovacao"
_ODD = re.compile(r"%(?:22|0[AD])|[^\w .,()+-]+")
"""A browser writes a quote and a line break of a name as %22, %0D and %0A."""
_SMALL = (64, 64)


@dataclass(frozen=True)
class SentProof:
    """A file as it came."""

    name: str
    raw: bytes


@dataclass(frozen=True)
class Proof:
    """A file that may be stored: the bytes as they came and what describes them."""

    raw: bytes
    sha256: str
    kind: str
    name: str


def hash_of_proof(raw: bytes) -> str:
    """The SHA-256 the file is known by."""
    return hashlib.sha256(raw).hexdigest()


def _clean_name(name: str, kind: str) -> str:
    """The name on one line, without a path, and with the ending of its real kind."""
    last = PurePosixPath(name.replace("\\", "/")).name
    plain = " ".join(_ODD.sub(" ", PurePosixPath(last).stem).split())
    return (plain[:PROOF_NAME_CHARS].strip(" .") or _NO_NAME) + _ENDINGS[kind]


def _ensure_whole(raw: bytes, kind: str) -> None:
    """Refuse a file that only starts like one of its kind."""
    if kind == _PDF:
        if _PDF_END not in raw:
            raise ProofKindError(ERR_PROOF_KIND)
        return
    try:
        with Image.open(BytesIO(raw)) as picture:
            if kind == _PNG:
                picture.verify()
            else:
                picture.draft("L", _SMALL)
                picture.load()
    except Exception as exc:
        raise ProofKindError(ERR_PROOF_KIND) from exc


def _checked(sent: SentProof) -> Proof:
    kind = next((kind for start, kind in _STARTS if sent.raw.startswith(start)), None)
    if kind is None:
        raise ProofKindError(ERR_PROOF_KIND)
    _ensure_whole(sent.raw, kind)
    name = _clean_name(sent.name, kind)
    return Proof(sent.raw, hash_of_proof(sent.raw), kind, name)


async def check_proof(sent: SentProof | None) -> Proof:
    """What is stored of ``sent``; raises when it is missing or not a proof."""
    if sent is None or not sent.raw:
        raise ProofRefusedError(ERR_PROOF_MISSING)
    if len(sent.raw) > MOST_PROOF_BYTES:
        raise ProofTooLargeError(ERR_PROOF_TOO_LARGE)
    return await asyncio.to_thread(_checked, sent)


__all__ = ["Proof", "SentProof", "check_proof", "hash_of_proof"]
