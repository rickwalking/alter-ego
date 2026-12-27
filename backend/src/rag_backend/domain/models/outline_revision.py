"""Changing an outline the way a person asked, and nothing else in it."""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope


@dataclass(frozen=True, kw_only=True)
class OutlineRevisionRequest:
    """The outline a person saw and what they asked for.

    ``wish`` is the new note and ``earlier`` the ones of the rounds before, which stay
    in force. ``roles`` is empty under a contract without roles. ``known_sources`` are
    the ids a slide may cite, and ``checked_sources`` their texts when each cited
    article has to be in one of them. ``goal`` is what the last slide asks for.
    """

    topic: str
    audience: str
    brief: str
    slides: list[dict[str, object]]
    wish: str
    earlier: tuple[str, ...] = ()
    sources: list[str] = field(default_factory=list)
    roles: tuple[str, ...] = ()
    known_sources: tuple[str, ...] = ()
    checked_sources: tuple[str, ...] = ()
    policy_context: str = ""
    thesis: str = ""
    goal: str = ""
    persona: PersonaProfile | None = None
    prompts: PromptScope = LEGACY_SCOPE


@dataclass(frozen=True)
class OutlineRevision:
    """The whole outline after the round, and what the planner says about it.

    ``changed`` are the 1-based slides that are different now; ``refused`` is true when
    a part of the wish was not met.
    """

    slides: list[dict[str, object]]
    changed: tuple[int, ...] = ()
    said: str = ""
    refused: bool = False


__all__ = ["OutlineRevision", "OutlineRevisionRequest"]
