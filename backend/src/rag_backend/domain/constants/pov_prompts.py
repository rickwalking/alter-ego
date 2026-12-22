"""Names of the "Ponto de Vista" and persona prompts (ADR-0021).

The prompt files and versions of each mode are in ``agents/prompts/packs``.
``PERSONA_POV_*`` name the persona block of the POV outline; a project with no
persona gets the explicit empty ``NO_PERSONA_CONTEXT``. The contract's copy limits
arrive in the instruction context and, as ``POV_VAR_SLIDE_LIMITS``, in the prompt.
"""

from __future__ import annotations

POV_VAR_SLIDE_LIMITS = "slide_limits"
HOOK_CANDIDATE_COUNT = 5
RECENT_HOOK_LIMIT = 10
OUTLINE_FIELD_HOOK_CANDIDATES = "hook_candidates"
OUTLINE_FIELD_OUTLINE_CHECKS = "outline_checks"
OUTLINE_CHECK_THESIS_EARLY = "thesis_early"
PERSONA_POV_PROMPT_DOMAIN = "persona_pov"
PERSONA_POV_PROMPT_CONTEXT = "context"
PERSONA_POV_PROMPT_VERSION = "v1"
NO_PERSONA_CONTEXT = ""
NO_PHRASES = "nenhuma"

__all__ = [
    "HOOK_CANDIDATE_COUNT",
    "NO_PERSONA_CONTEXT",
    "NO_PHRASES",
    "OUTLINE_CHECK_THESIS_EARLY",
    "OUTLINE_FIELD_HOOK_CANDIDATES",
    "OUTLINE_FIELD_OUTLINE_CHECKS",
    "PERSONA_POV_PROMPT_CONTEXT",
    "PERSONA_POV_PROMPT_DOMAIN",
    "PERSONA_POV_PROMPT_VERSION",
    "POV_VAR_SLIDE_LIMITS",
    "RECENT_HOOK_LIMIT",
]
