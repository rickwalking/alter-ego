"""What the research found, as text for a writer who may state nothing else."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_RESEARCH_FINDINGS,
)
from rag_backend.domain.research_corrections import corrections_text
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

_POINTS, _SUMMARY = "key_points", "summary"
_BRIEF, _SOURCES, _CONTENT = "brief", "sources", "content"
_SOURCE_TYPE = "source_type"


def _facts_of(finding: Mapping[str, object]) -> Iterator[str]:
    summary, points = finding.get(_SUMMARY), finding.get(_POINTS)
    if isinstance(summary, str):
        yield summary.strip()
    for each in points if isinstance(points, list) else []:
        if isinstance(each, str):
            yield each.strip()


def _dicts(value: object) -> list[Mapping[str, object]]:
    listed = value if isinstance(value, list) else []
    return [each for each in listed if isinstance(each, Mapping)]


def _own_texts(state: Mapping[str, object]) -> Iterator[str]:
    """The whole text of the studio's own sources, of which findings have a line each."""
    brief = state.get(_BRIEF)
    for source in _dicts(brief.get(_SOURCES) if isinstance(brief, Mapping) else None):
        text = source.get(_CONTENT)
        if source.get(_SOURCE_TYPE) == SEED_SOURCE_TYPE and isinstance(text, str):
            yield text.strip()


def known_facts(state: Mapping[str, object]) -> str:
    """The corrections, every point of the research, and the studio's own sources."""
    findings = _dicts(state.get(STATE_FIELD_RESEARCH_FINDINGS))
    facts = (fact for finding in findings for fact in _facts_of(finding) if fact)
    listed = "\n".join(f"- {fact}" for fact in dict.fromkeys(facts))
    corrected = corrections_text(state.get(_BRIEF))
    parts = (corrected, listed, *_own_texts(state))
    return "\n\n".join(text for text in parts if text)


__all__ = ["known_facts"]
