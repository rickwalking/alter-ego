"""What the research settled, for everybody who writes after it.

A person corrects something at the research review, or the topic itself claims something
false. The sources alone do not carry that on: the outline is planned from the topic and
the summaries. So the corrections are kept beside the brief and go with it to every
writer, and the person is told what is there and what is not.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.known_facts import (
    known_facts,
    known_pages,
)
from rag_backend.application.services.carousel.research_sources import Researched
from rag_backend.domain.constants.carousel_workflow import PHASE_RESEARCH
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_RESEARCH_FINDINGS,
)
from rag_backend.domain.models.research_judgement import (
    ResearchToSettle,
    SettledResearch,
)
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.research_corrections import CORRECTIONS_KEY
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer

logger = structlog.get_logger(__name__)

LOG_RESEARCH_NOT_SETTLED = "research_not_settled"
_BRIEF, _SOURCES = "brief", "sources"


class Settler(Protocol):
    """Whoever reads the finished research once more."""

    async def settle_research(self, request: ResearchToSettle) -> SettledResearch:
        """What the texts must respect, and what the research has of a wish."""
        ...


def facts_of(
    sources: Sequence[Mapping[str, str]], findings: Sequence[Mapping[str, object]]
) -> str:
    """What the research says, as text."""
    return known_facts({
        STATE_FIELD_RESEARCH_FINDINGS: list(findings),
        _BRIEF: {_SOURCES: list(sources)},
    })


def pages_of(sources: Sequence[Mapping[str, str]]) -> tuple[SourcePage, ...]:
    """What the sources themselves say."""
    return known_pages({_BRIEF: {_SOURCES: list(sources)}})


async def settled(
    settler: Settler, request: ResearchToSettle
) -> SettledResearch | None:
    """The last reading; None when it failed, which holds nothing up."""
    try:
        return await settler.settle_research(request)
    except Exception as exc:
        logger.warning(LOG_RESEARCH_NOT_SETTLED, error=type(exc).__name__)
        return None


async def opening_state(
    settler: Settler,
    given: EditorialWorkflowStartInput,
    found: tuple[Researched, list[dict[str, object]]],
) -> tuple[dict[str, object], dict[str, object]]:
    """The brief a new carousel starts with, and the state beside it.

    A false claim in the topic is told at once. Without a source about the topic there is
    nothing to read again, and the answer that says so stays.
    """
    research, findings = found
    brief: dict[str, object] = {
        "topic": given.topic,
        "audience": given.audience,
        _BRIEF: given.brief,
        _SOURCES: research.sources,
    }
    fields = {STATE_FIELD_RESEARCH_FINDINGS: findings, **research.state_fields}
    if not findings:
        return brief, fields
    last = await settled(
        settler,
        ResearchToSettle(
            topic=given.topic,
            brief=given.brief,
            facts=facts_of(research.sources, findings),
            pages=pages_of(research.sources),
        ),
    )
    if last is None or not last.corrections:
        return brief, fields
    brief[CORRECTIONS_KEY] = list(last.corrections)
    if last.said:
        answer = RoundAnswer(outcome=RoundOutcome.CHANGED, said=last.said)
        fields.update(with_answer(fields, PHASE_RESEARCH, answer))
    return brief, fields


__all__ = ["Settler", "facts_of", "opening_state", "pages_of", "settled"]
