"""Names of the prompt packs and of the texts a pack provides."""

from __future__ import annotations

from enum import StrEnum

PROMPT_PACK_LEGACY = "legacy"
PROMPT_PACK_BUSINESS_V1 = "business/v1"
PROMPT_PACK_BUSINESS_V2 = "business/v2"
PROMPT_PACK_BUSINESS_V3 = "business/v3"
PROMPT_PACK_BUSINESS_V4 = "business/v4"
PROMPT_PACK_BUSINESS_V5 = "business/v5"
PROMPT_PACK_BUSINESS_V6 = "business/v6"
PROMPT_PACK_PERSONAL_V1 = "personal/v1"
PROMPT_PACK_AUTHOR = "author/v1"
"""The personal prompts without the owner's trade; no profile names this pack."""
PROMPT_PACK_STUDIO_V1 = "studio/v1"
PROMPT_PACK_STUDIO_V2 = "studio/v2"
PROMPT_PACK_STUDIO_V3 = "studio/v3"
ANY_MODE = "*"


class PromptCapability(StrEnum):
    """One text the editorial pipeline asks a model for.

    The ``fixed`` ones serve the first contracts, whose slides have no roles. The
    legacy pack leaves the persona, voice and slide fix ones out: their callers render
    the personal files themselves.
    """

    OUTLINE = "outline"
    OUTLINE_FIXED = "outline_fixed"
    HOOK = "hook"
    CONTENT = "content"
    CONTENT_FIXED = "content_fixed"
    CAPTION = "caption"
    TRANSLATION = "translation"
    PERSONA_ENFORCE = "persona_enforce"
    PERSONA_EVALUATE = "persona_evaluate"
    SLIDE_FIX = "slide_fix"
    VOICE_REWRITE = "voice_rewrite"


__all__ = [
    "ANY_MODE",
    "PROMPT_PACK_AUTHOR",
    "PROMPT_PACK_BUSINESS_V1",
    "PROMPT_PACK_BUSINESS_V2",
    "PROMPT_PACK_BUSINESS_V3",
    "PROMPT_PACK_BUSINESS_V4",
    "PROMPT_PACK_BUSINESS_V5",
    "PROMPT_PACK_BUSINESS_V6",
    "PROMPT_PACK_LEGACY",
    "PROMPT_PACK_PERSONAL_V1",
    "PROMPT_PACK_STUDIO_V1",
    "PROMPT_PACK_STUDIO_V2",
    "PROMPT_PACK_STUDIO_V3",
    "PromptCapability",
]
