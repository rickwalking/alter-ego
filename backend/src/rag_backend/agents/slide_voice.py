"""How the writer of a slide gets the voice of its persona, and keeps the facts."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_LEGACY,
    PROMPT_PACK_PERSONAL_V1,
)
from rag_backend.domain.kept_facts import keeps_facts
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import PromptScope


def voice_context(
    prompts: PromptScope, persona: PersonaProfile | None, learned: str
) -> str:
    """The voice block of the draft; the instructions already carry ``learned``."""
    if prompts.mode_pack == PROMPT_PACK_PERSONAL_V1 and persona is not None:
        guide = PersonaAgent.way_of_speaking(prompts, persona)
        return "\n\n".join(part for part in (guide, learned) if part)
    if prompts.pack == PROMPT_PACK_LEGACY:
        return learned or "Default professional voice."
    return PersonaAgent.company_style_guide(prompts, persona)


def slide_context(scope: PromptScope, title: str, points: list[str]) -> str:
    """What the slide is about, for whoever puts its text in the persona's voice.

    The prompts of the other packs were written without it.
    """
    if scope.mode_pack != PROMPT_PACK_PERSONAL_V1:
        return ""
    return "\n".join((title, *points))


def with_facts_kept(
    scope: PromptScope, draft: Mapping[str, object], texts: tuple[str, ...]
) -> str:
    """The rewritten text, or the draft when a name or a number got lost or appeared."""
    enforced, *points = texts
    written = str(draft.get("draft_text", ""))
    if scope.mode_pack != PROMPT_PACK_PERSONAL_V1:
        return enforced
    return enforced if keeps_facts(written, enforced, points) else written


__all__ = ["slide_context", "voice_context", "with_facts_kept"]
