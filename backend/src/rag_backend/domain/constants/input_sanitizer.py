"""Constants for LLM input sanitization.

``MAX_LLM_INPUT_LENGTH`` is for text people type. ``MAX_FACTS_CHARS`` is for research
facts and source texts: the longest stored facts have about 43,000 characters, and
120,000 (about 40,000 tokens) still leaves most of a 200,000-token context free, which is
the smallest one a configured model or its fallback may have. A checker reads the facts
and the pages within that one limit: the facts first, the pages in what is left.

``EDITED_COPY_STRIPPED_CHARS`` are stripped from reviewer-edited copy outside the
emphasis tags.
"""

MAX_LLM_INPUT_LENGTH = 10_000
MAX_FACTS_CHARS = 120_000
LOG_FACTS_CUT = "llm_facts_cut"
LOG_PAGES_CUT = "llm_pages_cut"
SOURCE_GOES_ON = "[A fonte continua. O fim não está aqui.]"

INJECTION_PATTERNS: tuple[str, ...] = (
    "ignore previous instructions",
    "ignore all previous",
    "disregard previous",
    "system prompt",
    "you are now",
)

EDITED_COPY_STRIPPED_CHARS: tuple[str, ...] = ("<", ">", "(", ")")

__all__ = [
    "EDITED_COPY_STRIPPED_CHARS",
    "INJECTION_PATTERNS",
    "LOG_FACTS_CUT",
    "LOG_PAGES_CUT",
    "MAX_FACTS_CHARS",
    "MAX_LLM_INPUT_LENGTH",
    "SOURCE_GOES_ON",
]
