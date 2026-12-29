"""Corrections that hold for every text of a carousel, kept beside its brief."""

from __future__ import annotations

from collections.abc import Mapping

CORRECTIONS_KEY = "corrections"
_HEADER = (
    "CORREÇÕES QUE VALEM ACIMA DO TEMA, DO BRIEFING E DAS FONTES "
    "(nenhum título, tópico ou texto pode dizer o contrário, nem o que uma delas "
    "proíbe, nem mais de leve):"
)


def corrections_in(brief: object) -> tuple[str, ...]:
    """The corrections stored with ``brief``."""
    raw = brief.get(CORRECTIONS_KEY) if isinstance(brief, Mapping) else None
    listed = raw if isinstance(raw, list) else []
    return tuple(each for each in listed if isinstance(each, str) and each.strip())


def corrections_text(brief: object) -> str:
    """The corrections as a writer reads them; empty when there is none."""
    found = corrections_in(brief)
    return "\n".join((_HEADER, *(f"- {each}" for each in found))) if found else ""


__all__ = ["CORRECTIONS_KEY", "corrections_in", "corrections_text"]
