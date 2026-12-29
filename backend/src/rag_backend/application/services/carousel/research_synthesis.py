"""What the research phase shows of each source.

A model sums up a source someone gave. The text of a source the company's profile ships
is read whole by every later step, so a summary would only cost minutes and could lose a
condition.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol

from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_DOCUMENT
from rag_backend.domain.constants.source_reference import (
    SOURCE_KEY_ADDRESS,
    SOURCE_KEY_AUTHOR,
    SOURCE_KEY_PUBLISHED,
    SOURCE_KEY_PUBLISHER,
)
from rag_backend.domain.run_work import WORK_SUMMING_UP, RunWork, site_of, tell_work
from rag_backend.domain.source_reference import is_unread, reference_of
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

_SOURCE_TYPE = "source_type"
_CONTENT = "content"
_ARTICLE = "Art. "
FINDING_UNREAD = "unread"


class SourceReader(Protocol):
    """Whoever sums up one source."""

    async def extract_key_points(
        self, title: str, content: str, source_type: str = SOURCE_TYPE_DOCUMENT
    ) -> dict[str, object]: ...


def own_source_findings(source: Mapping[str, str]) -> dict[str, object] | None:
    """The opening line of each article; None for a source someone else gave."""
    if source.get(_SOURCE_TYPE) != SEED_SOURCE_TYPE:
        return None
    lines = source.get(_CONTENT, "").splitlines()
    articles = [line.strip() for line in lines if line.startswith(_ARTICLE)]
    return {"key_points": articles, "summary": "", "from_studio": True}


def unread_finding(source: Mapping[str, str]) -> dict[str, object] | None:
    """What is shown for a link nobody could read; None for a source with text.

    No model sees it: from an address alone it would write what it remembers.
    """
    if not is_unread(source):
        return None
    address = source.get(_CONTENT, "").strip()
    return {
        SOURCE_KEY_ADDRESS: address,
        "key_points": [],
        "summary": "",
        FINDING_UNREAD: True,
    }


def _known_facts(source: Mapping[str, str]) -> dict[str, object]:
    """Publisher, author, day and address, as far as they are known."""
    reference = reference_of(source)
    if reference is None:
        return {}
    facts = {
        SOURCE_KEY_ADDRESS: reference.address,
        SOURCE_KEY_PUBLISHER: reference.publisher,
        SOURCE_KEY_AUTHOR: reference.author,
        SOURCE_KEY_PUBLISHED: reference.published,
    }
    return {key: value for key, value in facts.items() if value}


async def synthesize_research(
    source_agent: SourceReader,
    sources: list[dict[str, str]],
) -> list[dict[str, object]]:
    """Extract research findings from source documents."""
    research_findings: list[dict[str, object]] = []
    for read, source in enumerate(sources):
        await tell_work(
            RunWork(
                WORK_SUMMING_UP,
                done=read,
                total=len(sources),
                site=site_of(source.get("url", "")),
            )
        )
        extracted = (
            own_source_findings(source)
            or unread_finding(source)
            or await source_agent.extract_key_points(
                title=source.get("title", ""),
                content=source.get("content", ""),
                source_type=source.get("source_type", SOURCE_TYPE_DOCUMENT),
            )
        )
        research_findings.append({
            "source": source.get("title", ""),
            **_known_facts(source),
            **extracted,
        })
    return research_findings


__all__ = ["own_source_findings", "synthesize_research", "unread_finding"]
