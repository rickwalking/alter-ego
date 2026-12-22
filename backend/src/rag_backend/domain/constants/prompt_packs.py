"""Names of the prompt packs and of the texts a pack provides."""

from __future__ import annotations

from enum import StrEnum

PROMPT_PACK_LEGACY = "legacy"
PROMPT_PACK_BUSINESS_V1 = "business/v1"
ANY_MODE = "*"


class PromptCapability(StrEnum):
    """One text the editorial pipeline asks a model for.

    The ``fixed`` ones serve the first contracts, whose slides have no roles.
    """

    OUTLINE = "outline"
    OUTLINE_FIXED = "outline_fixed"
    HOOK = "hook"
    CONTENT = "content"
    CONTENT_FIXED = "content_fixed"
    CAPTION = "caption"
    TRANSLATION = "translation"


__all__ = [
    "ANY_MODE",
    "PROMPT_PACK_BUSINESS_V1",
    "PROMPT_PACK_LEGACY",
    "PromptCapability",
]
