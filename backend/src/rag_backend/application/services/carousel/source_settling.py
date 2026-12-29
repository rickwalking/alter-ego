"""Write the source lines of a carousel's texts the way its sources are known."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from functools import partial
from typing import Protocol, Self, TypeVar

from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_OUTLINE
from rag_backend.domain.source_lines import SourceBook
from rag_backend.domain.unknown_facts import without_unknown_facts


class SourcesAgent(Protocol):
    """An agent that can be told which pages it may name."""

    def with_sources(self, lines: Sequence[str]) -> Self:
        """This agent, knowing the pages in ``lines``."""
        ...


_AgentT = TypeVar("_AgentT", bound=SourcesAgent)


def agent_for_sources(agent: _AgentT, book: SourceBook | None) -> _AgentT:
    """``agent`` with the pages it may name; without a page it stays as it is."""
    pages = book.references if book else ()
    if not pages:
        return agent
    return agent.with_sources([page.line(LANGUAGE_PT, full=True) for page in pages])


def with_written(
    book: SourceBook | None, drafts: Sequence[Mapping[str, object]]
) -> SourceBook | None:
    """The book for texts made from ``drafts``: a name the drafts kept may stay."""
    if book is None:
        return None
    written = json.dumps(list(drafts), ensure_ascii=False, default=str)
    return replace(book, given=f"{book.given}\n{written}")


def _rewritten(value: object, rewrite: Callable[[str], str]) -> object:
    """``value`` with ``rewrite`` applied to every text in it."""
    if isinstance(value, str):
        return rewrite(value)
    if isinstance(value, list):
        return [_rewritten(each, rewrite) for each in value]
    if isinstance(value, Mapping):
        return {key: _rewritten(each, rewrite) for key, each in value.items()}
    return value


def planned_without_unknown(updates: Mapping[str, object]) -> dict[str, object]:
    """The planned slides without a word about dates or authors nobody knows.

    The points of a slide are drawn from the plan, so a remark there reaches the slide.
    """
    planned = dict(updates)
    if STATE_FIELD_OUTLINE in planned:
        planned[STATE_FIELD_OUTLINE] = _rewritten(
            planned[STATE_FIELD_OUTLINE], without_unknown_facts
        )
    return planned


def settle_sources(
    texts: Mapping[str, object], book: SourceBook | None
) -> dict[str, object]:
    """A slide's texts, or its translation, with true source lines."""
    if book is None:
        return dict(texts)
    settle = partial(_rewritten, rewrite=book.settle)
    return {key: settle(value) for key, value in texts.items()}


def with_true_sources(
    drafts: Sequence[object], book: SourceBook | None
) -> list[object]:
    """Drafts that were changed after they were written, with true source lines."""
    return [
        settle_sources(each, book) if isinstance(each, Mapping) else each
        for each in drafts
    ]


__all__ = [
    "SourcesAgent",
    "agent_for_sources",
    "planned_without_unknown",
    "settle_sources",
    "with_true_sources",
    "with_written",
]
