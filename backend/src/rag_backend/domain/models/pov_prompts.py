"""Inputs of the "Ponto de Vista" prompts (ADR-0021).

Plain data in the domain layer so both the agents and the application
generators can use them without an agents <-> application import: the caller
resolves the contract, the roles and the policy context and passes them in.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_backend.domain.models.news_quote import NewsQuote
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import (
    LEGACY_POV_SCOPE,
    LEGACY_SCOPE,
    PromptScope,
)


@dataclass(frozen=True, kw_only=True)
class PovThesis:
    """The owner's thesis and proof; the model may sharpen, never invent.

    ``prompts`` is the pack and mode (``pov`` or ``pov_news``) that voice it; for
    ``pov_news``, ``quotes`` are the verified quotes the content may place by id.
    """

    thesis: str
    personal_proof: str = ""
    pov_format: str = ""
    prompts: PromptScope = LEGACY_POV_SCOPE
    quotes: tuple[NewsQuote, ...] = ()


@dataclass(frozen=True, kw_only=True)
class PovOutlineRequest:
    """One POV outline: the brief, the owner's thesis and the contract roles.

    ``persona`` is the project's persona that voices the outline (None = none).
    """

    topic: str
    audience: str
    brief: str
    sources: list[str] = field(default_factory=list)
    pov: PovThesis
    roles: tuple[str, ...]
    policy_context: str = ""
    persona: PersonaProfile | None = None


@dataclass(frozen=True, kw_only=True)
class PovHookRequest:
    """Five slide-1 hook candidates for a thesis.

    ``recent_hooks`` are the owner's recent slide-1 openings; the prompt
    forbids reusing them or their formulas.
    """

    topic: str
    audience: str
    pov: PovThesis
    recent_hooks: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class RadarHookRequest:
    """Five Radar IA slide-1 hooks from the brief and the sources."""

    topic: str
    audience: str
    brief: str
    sources: list[str] = field(default_factory=list)
    prompts: PromptScope = LEGACY_SCOPE


@dataclass(frozen=True, kw_only=True)
class PovSlideContext:
    """What a POV slide draft needs beyond the generic slide inputs."""

    pov: PovThesis
    role: str
    slide_count: int
    hook_text: str = ""
    cta_copy: str = ""


@dataclass(frozen=True, kw_only=True)
class SlidePolicyContext:
    """The project's contract for a slide draft (role contracts only).

    ``pov`` is set for "Ponto de Vista" projects; Radar IA v4 drafts pass only
    the policy version and deck size so the instruction uses the right map.
    ``policy_context`` is the sized contract rendered for the prompt (the caller
    sizes it). For the Radar IA v7 prompts, ``roles`` is the contract's roles in
    order (outline) and ``role`` this slide's role with the chosen hook (content).
    ``prompts`` is the pack and mode of the project. ``known_sources`` are the ids an
    outline may cite, when its contract asks for citations. ``checked_sources`` are
    their texts, when each cited article must be found in one of them.
    ``source_passage`` is what the source this slide cites says.
    """

    policy_version: str
    slide_count: int
    pov: PovSlideContext | None = None
    policy_context: str = ""
    roles: tuple[str, ...] = ()
    role: str = ""
    hook_text: str = ""
    prompts: PromptScope = LEGACY_SCOPE
    known_sources: tuple[str, ...] = ()
    checked_sources: tuple[str, ...] = ()
    source_passage: str = ""


@dataclass(frozen=True, kw_only=True)
class SizedOutlineRequest:
    """One outline call (Radar IA): the brief, its sources and optional sizing.

    ``sizing`` is None for the legacy fixed contract (v1-v3); ``prompts`` is the
    pack and mode of the project under either contract.
    """

    topic: str
    audience: str
    brief: str
    sources: list[str] = field(default_factory=list)
    sizing: SlidePolicyContext | None = None
    prompts: PromptScope = LEGACY_SCOPE


__all__ = [
    "PovHookRequest",
    "PovOutlineRequest",
    "PovSlideContext",
    "PovThesis",
    "RadarHookRequest",
    "SizedOutlineRequest",
    "SlidePolicyContext",
]
