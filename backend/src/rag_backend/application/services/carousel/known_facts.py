"""What the research found, for a writer or a checker who may state nothing else.

The facts are the corrections, the points of every source and the studio's own sources.
The pages are the texts the plan was made from, which the points only sum up.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping

from rag_backend.domain.company_documents import DOCUMENT_SITE, is_company_document
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_RESEARCH_FINDINGS,
)
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.research_corrections import corrections_text
from rag_backend.domain.source_reference import reference_of
from rag_backend.domain.source_standing import RIVAL_ORIGIN, is_rival
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

_POINTS, _SUMMARY = "key_points", "summary"
_BRIEF, _SOURCES, _CONTENT = "brief", "sources", "content"
_SOURCE_TYPE = "source_type"
_ONLY_AN_ADDRESS = re.compile(r"https?://\S+")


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


def _sources(state: Mapping[str, object]) -> list[Mapping[str, object]]:
    brief = state.get(_BRIEF)
    return _dicts(brief.get(_SOURCES) if isinstance(brief, Mapping) else None)


def _own_texts(state: Mapping[str, object]) -> Iterator[str]:
    """The whole text of the studio's own sources, of which findings have a line each."""
    for source in _sources(state):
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


def _note(source: Mapping[str, object]) -> str:
    """What to read instead of a site, for a source that must not pass as official."""
    if is_company_document(source):
        return DOCUMENT_SITE
    return RIVAL_ORIGIN if is_rival(source) else ""


def known_pages(state: Mapping[str, object]) -> tuple[SourcePage, ...]:
    """The text of every source but the studio's own, which the facts hold whole.

    A page nobody could read has only its address for a text, and is left out.
    """
    pages = []
    for number, source in enumerate(_sources(state), 1):
        raw = source.get(_CONTENT)
        text = raw.strip() if isinstance(raw, str) else ""
        own = source.get(_SOURCE_TYPE) == SEED_SOURCE_TYPE
        if own or not text or _ONLY_AN_ADDRESS.fullmatch(text):
            continue
        reference = None if is_rival(source) else reference_of(source)
        site = _note(source)
        pages.append(SourcePage(number, text, reference.site if reference else site))
    return tuple(pages)


__all__ = ["known_facts", "known_pages"]
