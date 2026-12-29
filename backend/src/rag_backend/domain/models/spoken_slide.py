"""A slide to say again in the voice of its persona."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class SpokenSlide:
    """Its title and plan, which stay, its texts, and what the voice judge noted."""

    title: str
    facts: tuple[str, ...]
    texts_json: str
    notes: tuple[str, ...] = ()


__all__ = ["SpokenSlide"]
