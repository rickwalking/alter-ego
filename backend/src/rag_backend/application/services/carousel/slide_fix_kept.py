"""A slide that only its voice holds is corrected with the facts and rules it had.

An attempt that loses a name or a number of the slide, or brings one that nobody gave, is
not scored: the next one is told which. The same goes for a word that makes a rule, such
as "cannot", "may" or "unless", and for a new "always", "guarantees" or "never".
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.persona_slide_scoring import voice_text
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.application.services.carousel.slide_plan import planned_facts
from rag_backend.application.services.carousel.slide_rules import (
    record_rule_changes,
)
from rag_backend.domain.constants.slide_fix import (
    ATTEMPT_CHANGED_FACTS,
    ATTEMPT_CHANGED_RULES,
    ISSUE_FACTS_ADDED_MESSAGE,
    ISSUE_FACTS_CHANGED,
    ISSUE_FACTS_LOST_MESSAGE,
    ISSUE_VOICE_SCORE_LOW,
)
from rag_backend.domain.kept_facts import FactChanges, KnownFacts, changed_facts
from rag_backend.domain.models.prompt_scope import PromptScope

Refusal = tuple[str, SlideIssue]


def held_by_voice(target: SlideTarget, prompts: PromptScope) -> bool:
    """Whether the correction of ``target`` is only about how it sounds."""
    codes = {issue.code for issue in target.issues}
    return prompts.keeps_rules and codes == {ISSUE_VOICE_SCORE_LOW}


def _refusal(attempt: str, changes: FactChanges) -> Refusal | None:
    told = (
        (ISSUE_FACTS_LOST_MESSAGE, changes.lost),
        (ISSUE_FACTS_ADDED_MESSAGE, changes.added),
    )
    messages = [
        message.format(facts=", ".join(facts)) for message, facts in told if facts
    ]
    if not messages:
        return None
    issue = SlideIssue(code=ISSUE_FACTS_CHANGED, message=". ".join(messages))
    return attempt, issue


def changed_text(
    target: SlideTarget, said: Mapping[str, object], state: Mapping[str, object]
) -> Refusal | None:
    """Why ``said`` is refused: a name, a number or a rule it changed."""
    known = KnownFacts((target.source, planned_facts(state, target.slide_index)))
    facts = changed_facts(voice_text(target.record), voice_text(said), known)
    rules = record_rule_changes(target.record, said)
    attempt = ATTEMPT_CHANGED_RULES if rules else ATTEMPT_CHANGED_FACTS
    return _refusal(attempt, facts + rules)


def shortened_rules(target: SlideTarget, shown: SlideTarget) -> Refusal | None:
    """Why the text made to fit is refused: a rule went with the words cut."""
    rules = record_rule_changes(target.record, shown.record)
    return _refusal(ATTEMPT_CHANGED_RULES, rules)


__all__ = ["Refusal", "changed_text", "held_by_voice", "shortened_rules"]
