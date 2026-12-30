"""Input sanitization helpers for LLM prompt construction."""

import re
from dataclasses import dataclass

import structlog

from rag_backend.domain.constants.input_sanitizer import (
    INJECTION_PATTERNS,
    LOG_FACTS_CUT,
    MAX_FACTS_CHARS,
    MAX_LLM_INPUT_LENGTH,
    SOURCE_GOES_ON,
)
from rag_backend.domain.copy_sanitize import sanitize_model_copy

logger = structlog.get_logger(__name__)

_INJECTION_RE = re.compile(
    "|".join(re.escape(pattern) for pattern in INJECTION_PATTERNS),
    flags=re.IGNORECASE,
)


def _strip_injection_patterns(value: str) -> str:
    """Remove injection phrases case-insensitively until none is left.

    Repeats so a phrase rebuilt by a removal ("ignore previous ignore previous
    instructions instructions") is removed too. Case is preserved.
    """
    cleaned = value
    while True:
        stripped = _INJECTION_RE.sub("", cleaned)
        if stripped == cleaned:
            return cleaned
        cleaned = stripped


def without_injection(value: str) -> str:
    """``value`` without the characters and phrases that give a prompt orders."""
    cleaned = value.replace("<", "").replace(">", "").replace("(", "").replace(")", "")
    return _strip_injection_patterns(cleaned)


def _harden(value: str) -> str:
    return without_injection(value)[:MAX_LLM_INPUT_LENGTH].strip()


@dataclass(frozen=True)
class SafeFacts:
    """Facts ready for a prompt; ``cut`` is true when their end is missing."""

    text: str
    cut: bool = False


def sanitize_facts(value: str) -> SafeFacts:
    """Research facts or a source text, hardened like :func:`sanitize_llm_input`.

    A checker that reads a part of the facts takes the rest for invented, so they have
    their own, larger limit. Beyond it the end is cut before a whole word, so no number is
    halved; the cut is logged and told to the caller.
    """
    cleaned = without_injection(value)
    if len(cleaned) <= MAX_FACTS_CHARS:
        return SafeFacts(cleaned.strip())
    logger.warning(LOG_FACTS_CUT, characters=len(cleaned), kept=MAX_FACTS_CHARS)
    whole_words = re.sub(r"\S+\Z", "", cleaned[:MAX_FACTS_CHARS])
    return SafeFacts(whole_words.strip(), cut=True)


def sanitize_source(value: str) -> str:
    """The text of one source, with the limit of facts; a cut one says so at its end."""
    source = sanitize_facts(value)
    return f"{source.text}\n{SOURCE_GOES_ON}" if source.cut else source.text


def sanitize_llm_input(value: str) -> str:
    """Strip injection-prone characters and patterns from text fed to an LLM.

    this used to lowercase the whole text (the patterns were matched
    on a lowercased copy). Topic, brief, audience and reviewer feedback reached
    the outline and drafting prompts in lowercase, and the model mirrored it:
    about 30 sentence-case blockers per run. The anti-injection intent is kept
    (``< > ( )`` stripped, injection phrases removed case-insensitively,
    length capped); only the case is preserved now. Same hardening as
    :func:`sanitize_display_input`.
    """
    return _harden(value)


def sanitize_display_input(value: str) -> str:
    """Sanitize user-edited FINAL published copy while PRESERVING case.

    Edited carousel slide copy is final display content; lowercasing it
    corrupted headings, acronyms and proper nouns and broke sentence-case
    validation. :func:`sanitize_llm_input` now preserves case too, so
    both apply the same hardening: strip ``< > ( )`` and injection patterns
    (case-insensitively) and cap the length.
    """
    return _harden(value)


_HTML_TAG_RE = re.compile(r"<[^>]*>")


def sanitize_web_content(value: str) -> str:
    """Sanitize scraped web content for LLM consumption.

    Gentler than sanitize_llm_input:
    - Strips HTML tags (but not parens or angle brackets in text)
    - Strips injection patterns
    - Preserves case (acronyms, proper nouns)
    - Preserves parentheses (code, math, URLs)
    - No length truncation (already truncated in scrape_url)
    """
    cleaned = _HTML_TAG_RE.sub("", value)
    lowered = cleaned.lower()
    for pattern in INJECTION_PATTERNS:
        lowered = lowered.replace(pattern, "")
    if lowered != cleaned:
        for pattern in INJECTION_PATTERNS:
            cleaned = cleaned.replace(pattern, "")
            cleaned = cleaned.replace(pattern.capitalize(), "")
            cleaned = cleaned.replace(pattern.title(), "")
    return cleaned.strip()


__all__ = [
    "SafeFacts",
    "sanitize_display_input",
    "sanitize_facts",
    "sanitize_llm_input",
    "sanitize_model_copy",
    "sanitize_source",
    "sanitize_web_content",
    "without_injection",
]
