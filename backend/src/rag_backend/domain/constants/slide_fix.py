"""Constants for the autopilot model fix of failing slides.

After the deterministic gate repair, each slide that still fails a blocking
copy rule (or scores under the voice floor) is rewritten by the fast model,
at most ``AUTOFIX_MODEL_ATTEMPTS`` times, then by the reasoning model at most
``AUTOFIX_ESCALATION_ATTEMPTS`` times (0 turns that off), then the run escalates.

A fixed slide the judge could not score keeps its old ``overall`` and is marked
for a re-score on the next tick, with the unscored count; after
``PERSONA_UNSCORED_MAX_TICKS`` unscored ticks the run escalates
``persona_judge_unavailable``.

``SLIDE_FIX_TIMEOUT_SECONDS`` bounds one rewrite call. It outlasts the reasoning
role's own timeout plus its fallback's (360 s + 300 s): a shorter bound cancelled a
slow call before the fallback could answer and counted it as a model error.
"""

from __future__ import annotations

AUTOFIX_MODEL_ATTEMPTS = 3
AUTOFIX_ESCALATION_ATTEMPTS = 1
MODEL_ROLE_FAST = "fast"
MODEL_ROLE_REASONING = "reasoning"
SLIDE_FIX_TIMEOUT_SECONDS = 720.0

SLIDE_FIX_PROMPT_DOMAIN = "carousel"
SLIDE_FIX_PROMPT_NAME = "slide_fix"
SLIDE_FIX_PROMPT_VERSION = "v1"

VAR_SLIDE_INDEX = "slide_index"
VAR_SLIDE_TYPE = "slide_type"
VAR_ROLE = "role"
VAR_SLIDE_JSON = "slide_json"
VAR_ISSUES = "issues"
VAR_SOURCE = "source"
VAR_STYLE_GUIDE = "style_guide"
VAR_HEADING_MAX = "heading_max_characters"
VAR_BODY_MAX = "body_max_characters"
VAR_VOICE_FLOOR = "voice_floor"
VAR_QUALITY_RUBRIC = "quality_rubric"
VAR_ONLY_VOICE = "only_voice"

PERSONA_SCORE_SLIDE_KEY = "slide_{index}"

PERSONA_SCORE_RESCORE_PENDING_KEY = "rescore_pending"
PERSONA_SCORE_UNSCORED_TICKS_KEY = "unscored_ticks"
PERSONA_UNSCORED_MAX_TICKS = 3

ISSUE_VOICE_SCORE_LOW = "voice_score_low"
ISSUE_VOICE_NOTE = "voice_note"
ISSUE_VOICE_SCORE_MESSAGE = "Voice match score {score:.0f} is under {floor:.0f}"
ISSUE_VOICE_POINTS = "voice_points"
ISSUE_VOICE_POINTS_MESSAGE = (
    "The voice score reads {list_field} together with the body. Return {list_field} in "
    '"pt" and "en" too. Say each neutral item the way the author talks, as one whole '
    "sentence no longer than now, with the same facts, names and numbers"
)
VOICE_GAIN_WORTH_SAVING = 10.0
"""Points a copy still under the floor must gain to replace the stored text."""
ISSUE_MODEL_ERROR = "model_error"
ISSUE_MODEL_UNPARSEABLE = "model_output_unparseable"
ISSUE_FACTS_CHANGED = "facts_changed"
ISSUE_FACTS_LOST_MESSAGE = "The last attempt lost {facts}, which must stay"
ISSUE_FACTS_ADDED_MESSAGE = "The last attempt added {facts}, which nobody gave"
ISSUE_LINE = "- {code} ({locale} {field}): {message}"

ATTEMPT_FIXED = "fixed"
ATTEMPT_STILL_FAILING = "still_failing"
ATTEMPT_MODEL_ERROR = "model_error"
ATTEMPT_UNPARSEABLE = "unparseable"
ATTEMPT_CHANGED_FACTS = "changed_facts"
ATTEMPT_CHANGED_RULES = "changed_rules"

LOG_SLIDE_FIX_ATTEMPT = "carousel_slide_fix_attempt"
LOG_SLIDE_FIX_APPLIED = "carousel_slide_fix_applied"
LOG_SLIDE_FIX_CONFLICT = "carousel_slide_fix_conflict"
LOG_SLIDE_FIX_DEADLINE = "carousel_slide_fix_deadline"
LOG_SLIDE_FIX_NOOP = "carousel_slide_fix_noop"

__all__ = [
    "ATTEMPT_CHANGED_FACTS",
    "ATTEMPT_CHANGED_RULES",
    "ATTEMPT_FIXED",
    "ATTEMPT_MODEL_ERROR",
    "ATTEMPT_STILL_FAILING",
    "ATTEMPT_UNPARSEABLE",
    "AUTOFIX_ESCALATION_ATTEMPTS",
    "AUTOFIX_MODEL_ATTEMPTS",
    "ISSUE_FACTS_ADDED_MESSAGE",
    "ISSUE_FACTS_CHANGED",
    "ISSUE_FACTS_LOST_MESSAGE",
    "ISSUE_LINE",
    "ISSUE_MODEL_ERROR",
    "ISSUE_MODEL_UNPARSEABLE",
    "ISSUE_VOICE_NOTE",
    "ISSUE_VOICE_POINTS",
    "ISSUE_VOICE_POINTS_MESSAGE",
    "ISSUE_VOICE_SCORE_LOW",
    "ISSUE_VOICE_SCORE_MESSAGE",
    "LOG_SLIDE_FIX_APPLIED",
    "LOG_SLIDE_FIX_ATTEMPT",
    "LOG_SLIDE_FIX_CONFLICT",
    "LOG_SLIDE_FIX_DEADLINE",
    "LOG_SLIDE_FIX_NOOP",
    "MODEL_ROLE_FAST",
    "MODEL_ROLE_REASONING",
    "PERSONA_SCORE_RESCORE_PENDING_KEY",
    "PERSONA_SCORE_SLIDE_KEY",
    "PERSONA_SCORE_UNSCORED_TICKS_KEY",
    "PERSONA_UNSCORED_MAX_TICKS",
    "SLIDE_FIX_PROMPT_DOMAIN",
    "SLIDE_FIX_PROMPT_NAME",
    "SLIDE_FIX_PROMPT_VERSION",
    "SLIDE_FIX_TIMEOUT_SECONDS",
    "VAR_BODY_MAX",
    "VAR_HEADING_MAX",
    "VAR_ISSUES",
    "VAR_ONLY_VOICE",
    "VAR_QUALITY_RUBRIC",
    "VAR_ROLE",
    "VAR_SLIDE_INDEX",
    "VAR_SLIDE_JSON",
    "VAR_SLIDE_TYPE",
    "VAR_SOURCE",
    "VAR_STYLE_GUIDE",
    "VAR_VOICE_FLOOR",
    "VOICE_GAIN_WORTH_SAVING",
]
