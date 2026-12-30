"""A slide to say again in the voice of its persona."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.kept_facts import NO_CHANGES, FactChanges


@dataclass(frozen=True, kw_only=True)
class SpokenSlide:
    """Its title and plan, which stay, its texts, and what the voice judge noted.

    ``limits`` is how long its texts may be. ``tried`` is a version that did not do, and
    ``changes`` the names and numbers that version lost or added. ``excess`` is each
    text that is longer than its limit.
    """

    title: str
    facts: tuple[str, ...]
    texts_json: str
    limits: str = ""
    notes: tuple[str, ...] = ()
    tried: str = ""
    changes: FactChanges = NO_CHANGES
    excess: tuple[str, ...] = ()


__all__ = ["SpokenSlide"]
