"""The text of a source the plan was made from, for whoever checks the texts."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourcePage:
    """``number`` is its place in the research; ``site`` is empty without an address."""

    number: int
    text: str
    site: str = ""


__all__ = ["SourcePage"]
