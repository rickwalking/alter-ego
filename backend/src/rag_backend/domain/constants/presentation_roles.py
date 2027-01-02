"""Per-slide roles on top of the five slide types (ADR-0021).

A contract may give each slide a ``role``. The role picks the prompt guidance
and the layout; the ``slide_type`` it maps to keeps every validator, casing
rule and translator working unchanged. ``ROLE_NEWS`` and the following roles
belong to Radar IA (``hero_lower_third_v4``), ``ROLE_OVERVIEW`` and ``ROLE_RULE`` to
the educational contract, ``ROLE_SCENE`` to ``ROLE_MEANING`` to the story contract and
``ROLE_FACT`` and ``ROLE_RECAP`` to the curiosities contract. Slides of
``CITED_ROLES`` name a source.

The deck-level role rules fire only when the contract declares their
severity, so Radar IA v4 is unchanged.
"""

from __future__ import annotations

from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CONTENT,
    SLIDE_TYPE_CTA,
    SLIDE_TYPE_INTRO,
    SLIDE_TYPE_SUMMARY,
)

ROLE_HOOK = "hook"
ROLE_REHOOK = "rehook"
ROLE_POV = "pov"
ROLE_POINT = "point"
ROLE_TWIST = "twist"
ROLE_SAVE = "save"
ROLE_CTA = "cta"
ROLE_NEWS = "news"
ROLE_IMPACT = "impact"
ROLE_VERDICT = "verdict"
ROLE_OVERVIEW = "overview"
ROLE_RULE = "rule"
ROLE_SCENE = "scene"
ROLE_EVENT = "event"
ROLE_TURN = "turn"
ROLE_MEANING = "meaning"
ROLE_FACT = "fact"
ROLE_RECAP = "recap"

ROLE_SLIDE_TYPES: dict[str, frozenset[str]] = {
    ROLE_HOOK: frozenset({SLIDE_TYPE_INTRO}),
    ROLE_REHOOK: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_POV: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_POINT: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_TWIST: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_SAVE: frozenset({SLIDE_TYPE_SUMMARY}),
    ROLE_CTA: frozenset({SLIDE_TYPE_CTA}),
    ROLE_NEWS: frozenset({SLIDE_TYPE_SUMMARY}),
    ROLE_IMPACT: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_VERDICT: frozenset({SLIDE_TYPE_CLOSING}),
    ROLE_OVERVIEW: frozenset({SLIDE_TYPE_SUMMARY}),
    ROLE_RULE: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_SCENE: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_EVENT: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_TURN: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_MEANING: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_FACT: frozenset({SLIDE_TYPE_CONTENT}),
    ROLE_RECAP: frozenset({SLIDE_TYPE_SUMMARY}),
}
KNOWN_ROLES: frozenset[str] = frozenset(ROLE_SLIDE_TYPES)
CITED_ROLES: frozenset[str] = frozenset({
    ROLE_RULE,
    ROLE_TWIST,
    ROLE_FACT,
    ROLE_NEWS,
})
CHECKLIST_ROLES: frozenset[str] = frozenset({ROLE_SAVE, ROLE_RECAP})
POINT_LIST_OF_ROLE: dict[str, str] = {
    ROLE_OVERVIEW: "summary_points",
    ROLE_SAVE: "summary_points",
    ROLE_RECAP: "summary_points",
    ROLE_NEWS: "summary_points",
    ROLE_VERDICT: "actions",
}

VIOLATION_HOOK_WORD_LIMIT = "hook_word_limit"
VIOLATION_FIRST_PERSON_MISSING = "first_person_missing"
VIOLATION_CITATION_MISSING = "citation_missing"

__all__ = [
    "CHECKLIST_ROLES",
    "CITED_ROLES",
    "KNOWN_ROLES",
    "POINT_LIST_OF_ROLE",
    "ROLE_CTA",
    "ROLE_EVENT",
    "ROLE_FACT",
    "ROLE_HOOK",
    "ROLE_IMPACT",
    "ROLE_MEANING",
    "ROLE_NEWS",
    "ROLE_OVERVIEW",
    "ROLE_POINT",
    "ROLE_POV",
    "ROLE_RECAP",
    "ROLE_REHOOK",
    "ROLE_RULE",
    "ROLE_SAVE",
    "ROLE_SCENE",
    "ROLE_SLIDE_TYPES",
    "ROLE_TURN",
    "ROLE_TWIST",
    "ROLE_VERDICT",
    "VIOLATION_CITATION_MISSING",
    "VIOLATION_FIRST_PERSON_MISSING",
    "VIOLATION_HOOK_WORD_LIMIT",
]
