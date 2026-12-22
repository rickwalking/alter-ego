"""Which prompt pack and content mode a carousel's prompts come from."""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_backend.domain.constants.content_mode import (
    CONTENT_MODE_POV,
    DEFAULT_CONTENT_MODE,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY


@dataclass(frozen=True, kw_only=True)
class PromptScope:
    """The carousel's pack (from its business profile) and content mode."""

    pack: str = PROMPT_PACK_LEGACY
    mode: str = DEFAULT_CONTENT_MODE


@dataclass(frozen=True)
class RenderedPrompt:
    """A prompt ready to send, its model settings and where it came from."""

    text: str
    model: dict[str, object] = field(default_factory=dict)
    trace: dict[str, str] = field(default_factory=dict)


LEGACY_SCOPE = PromptScope()
LEGACY_POV_SCOPE = PromptScope(mode=CONTENT_MODE_POV)

__all__ = ["LEGACY_POV_SCOPE", "LEGACY_SCOPE", "PromptScope", "RenderedPrompt"]
