"""Put how the studio wants a step done before the prompt of that step.

It comes first, so the rules, the limits and the answer format are read after it. It
stays outside the bounded instruction context and pushes no rule out of it.
"""

from __future__ import annotations

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PromptScope

_DOMAIN = "studio_team"
_NAME = "way_of_working"
_VERSION = "v1"

_STORY = frozenset({
    PromptCapability.OUTLINE,
    PromptCapability.OUTLINE_FIXED,
    PromptCapability.HOOK,
})
_WRITING = frozenset({
    PromptCapability.CONTENT,
    PromptCapability.CONTENT_FIXED,
    PromptCapability.CAPTION,
    PromptCapability.SLIDE_FIX,
    PromptCapability.VOICE_REWRITE,
})


def with_note(note: str, prompt: str) -> str:
    """``prompt`` after the studio's ``note``; without one, ``prompt`` itself."""
    text = sanitize_llm_input(note)
    if not text:
        return prompt
    block, _model = render_prompt(
        _DOMAIN, _NAME, {_NAME: delimited(text, _NAME)}, version=_VERSION
    )
    return f"{block.strip()}\n\n{prompt}"


def with_scope_notes(
    scope: PromptScope, capability: PromptCapability, prompt: str
) -> str:
    """``prompt`` after what the studio told whoever does that step.

    A template that draws from the object library has its pictures chosen in the slide
    plan, so the design member's note goes there.
    """
    if capability in _WRITING:
        return with_note(scope.notes.writing, prompt)
    if capability not in _STORY:
        return prompt
    if capability is PromptCapability.OUTLINE and scope.draws_objects:
        prompt = with_note(scope.notes.design, prompt)
    return with_note(scope.notes.story, prompt)


__all__ = ["with_note", "with_scope_notes"]
