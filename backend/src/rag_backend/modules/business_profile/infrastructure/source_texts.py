"""Sources shipped with the release, so a rule can be checked without the network.

A prompt keeps only the start of a long source, so a law is shipped in parts that each
fit. ``shipped_sources/README.md`` says where each text comes from.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rag_backend.domain.constants import ENCODING_UTF8

_TEXTS_DIR = Path(__file__).parent / "shipped_sources"


@dataclass(frozen=True)
class ShippedPart:
    """One part of a shipped source: what it is about, and its text."""

    subject: str
    text: str


_FILES: dict[str, tuple[tuple[str, str], ...]] = {
    "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2024/lei/L15040.htm": (
        ("seguros sobre a vida", "lei-15040-2024-vida.txt"),
        ("formação e duração do contrato", "lei-15040-2024-contratacao.txt"),
        ("prêmio", "lei-15040-2024-premio.txt"),
        ("sinistro", "lei-15040-2024-sinistro.txt"),
        ("regulação e liquidação de sinistros", "lei-15040-2024-regulacao.txt"),
        ("prescrição", "lei-15040-2024-prescricao.txt"),
    ),
}


def shipped_parts(url: str) -> tuple[ShippedPart, ...]:
    """The shipped text of the source at ``url``; empty when it is not shipped."""
    return tuple(
        ShippedPart(subject, (_TEXTS_DIR / name).read_text(encoding=ENCODING_UTF8))
        for subject, name in _FILES.get(url, ())
    )


__all__ = ["ShippedPart", "shipped_parts"]
