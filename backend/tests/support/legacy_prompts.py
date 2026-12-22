"""The prompt files the legacy pack uses, for tests of one prompt's text."""

from __future__ import annotations

from rag_backend.agents.prompts.pack_manifest import PackPrompt, scope_prompt
from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PromptScope

POV_MODES = ("pov", "pov_news")


def legacy_file(mode: str, capability: PromptCapability) -> PackPrompt:
    """The file the legacy pack uses for ``capability`` in ``mode``."""
    return scope_prompt(PromptScope(mode=mode), capability)


def legacy_text(
    mode: str, capability: PromptCapability, variables: dict[str, object]
) -> str:
    """That file rendered with ``variables``."""
    return render_scoped_prompt(PromptScope(mode=mode), capability, variables).text


__all__ = ["POV_MODES", "legacy_file", "legacy_text"]
