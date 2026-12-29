"""Write the source lines of a carousel's texts the way its sources are known."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from functools import partial
from typing import Protocol, Self, TypeVar

from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.source_lines import SourceBook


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


def _settled(value: object, book: SourceBook) -> object:
    if isinstance(value, str):
        return book.settle(value)
    if isinstance(value, list):
        return [_settled(each, book) for each in value]
    if isinstance(value, Mapping):
        return {key: _settled(each, book) for key, each in value.items()}
    return value


def settle_sources(
    texts: Mapping[str, object], book: SourceBook | None
) -> dict[str, object]:
    """A slide's texts, or its translation, with true source lines."""
    if book is None:
        return dict(texts)
    settle = partial(_settled, book=book)
    return {key: settle(value) for key, value in texts.items()}


__all__ = ["SourcesAgent", "agent_for_sources", "settle_sources", "with_written"]
