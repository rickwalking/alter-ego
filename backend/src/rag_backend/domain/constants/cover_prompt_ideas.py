"""Limits and contract strings of the cover-photo prompt ideas ("Mais ideias").

The create form shows a curated catalogue of prompts for a new cover photo;
"Mais ideias" asks the fast LLM queue for ideas tailored to the carousel topic
and palette. Only the topic and the palette reach the model, never personal data.
``IDEA_CALLS`` calls run at the same time and ask for ``IDEAS_PER_CALL`` ideas
each: the fast model took 14-27 seconds for two ideas and up to a minute for six.
The v4 prompt gives each call its own kind of photo. An answer with fewer than
``IDEA_MIN_COUNT`` usable ideas gets ``IDEA_ATTEMPTS`` rounds in all; the response
carries at most ``IDEA_MAX_COUNT``. ``IDEA_MAX_LEN`` bounds one prompt so it fits
the prompt field. Ideas are objects (``location``, ``pose``, ..., ``prompt``): one
repeating another's location and pose, or with a hex code, is dropped.
Each call gets ``IDEAS_TIMEOUT_SECONDS``. After ``IDEAS_WAIT_FOR_ALL_SECONDS`` the
request no longer waits for a late call once it has enough ideas, and it ends
within ``IDEAS_TOTAL_SECONDS``, below the 100 seconds of the edge proxy.
``IDEAS_MAX_TOKENS`` matches the chat models' 32000 default: the fast models spend
this budget on reasoning before they answer, up to about 6k tokens in prod, so the
timeout is the real bound.
"""

from __future__ import annotations

from enum import StrEnum


class IdeaLocale(StrEnum):
    """The language the ideas are written in (the dashboard's locale)."""

    PT = "pt"
    EN = "en"


IDEA_MIN_COUNT: int = 3
IDEA_MAX_COUNT: int = 6
IDEA_CALLS: int = 3
IDEAS_PER_CALL: int = 2
IDEA_ATTEMPTS: int = 2
IDEA_MIN_LEN: int = 12
IDEA_MAX_LEN: int = 400
TOPIC_MIN_LEN: int = 3
TOPIC_MAX_LEN: int = 500

IDEAS_TEMPERATURE: float = 0.9
IDEAS_MAX_TOKENS: int = 32000
IDEAS_TIMEOUT_SECONDS: float = 45.0
IDEAS_WAIT_FOR_ALL_SECONDS: float = 30.0
IDEAS_TOTAL_SECONDS: float = 75.0

KEY_IDEAS: str = "ideas"
IDEA_FORBIDDEN_CHARS: tuple[str, ...] = ("<", ">", "{", "}")

LANGUAGE_BY_LOCALE: dict[IdeaLocale, str] = {
    IdeaLocale.PT: "Brazilian Portuguese",
    IdeaLocale.EN: "English",
}
NO_PALETTE_HINT: str = "no fixed palette; pick colours that suit the topic"

PROMPT_DOMAIN_COVER_PROMPT: str = "cover_prompt"
PROMPT_COVER_PROMPT_IDEAS: str = "ideas"
PROMPT_COVER_PROMPT_IDEAS_VERSION: str = "v4"
KEY_IDEA_PROMPT: str = "prompt"
KEY_IDEA_LOCATION: str = "location"
KEY_IDEA_POSE: str = "pose"
KEY_IDEA_WARDROBE: str = "wardrobe"
KEY_IDEA_ANGLE: str = "angle"
KEY_IDEA_LIGHT: str = "light"
IDEA_HEX_PATTERN: str = r"#[0-9a-fA-F]{3,8}\b"
TRACE_PHASE_COVER_PROMPT_IDEAS: str = "cover_prompt_ideas"
TRACE_AGENT_COVER_PROMPT_IDEAS: str = "cover_prompt_ideas"
TRACE_CONTENT_TYPE_CAROUSEL: str = "carousel"

ERR_COVER_PROMPT_IDEAS_UNAVAILABLE: str = "cover_prompt_ideas_unavailable"
ERR_TOPIC_TOO_SHORT: str = "topic is too short"
LOG_COVER_IDEAS_CALL_FAILED: str = "cover_prompt_ideas_call_failed"

__all__ = [
    "ERR_COVER_PROMPT_IDEAS_UNAVAILABLE",
    "ERR_TOPIC_TOO_SHORT",
    "IDEAS_MAX_TOKENS",
    "IDEAS_PER_CALL",
    "IDEAS_TEMPERATURE",
    "IDEAS_TIMEOUT_SECONDS",
    "IDEAS_TOTAL_SECONDS",
    "IDEAS_WAIT_FOR_ALL_SECONDS",
    "IDEA_ATTEMPTS",
    "IDEA_CALLS",
    "IDEA_FORBIDDEN_CHARS",
    "IDEA_HEX_PATTERN",
    "IDEA_MAX_COUNT",
    "IDEA_MAX_LEN",
    "IDEA_MIN_COUNT",
    "IDEA_MIN_LEN",
    "KEY_IDEAS",
    "KEY_IDEA_ANGLE",
    "KEY_IDEA_LIGHT",
    "KEY_IDEA_LOCATION",
    "KEY_IDEA_POSE",
    "KEY_IDEA_PROMPT",
    "KEY_IDEA_WARDROBE",
    "LANGUAGE_BY_LOCALE",
    "LOG_COVER_IDEAS_CALL_FAILED",
    "NO_PALETTE_HINT",
    "PROMPT_COVER_PROMPT_IDEAS",
    "PROMPT_COVER_PROMPT_IDEAS_VERSION",
    "PROMPT_DOMAIN_COVER_PROMPT",
    "TOPIC_MAX_LEN",
    "TOPIC_MIN_LEN",
    "TRACE_AGENT_COVER_PROMPT_IDEAS",
    "TRACE_CONTENT_TYPE_CAROUSEL",
    "TRACE_PHASE_COVER_PROMPT_IDEAS",
    "IdeaLocale",
]
