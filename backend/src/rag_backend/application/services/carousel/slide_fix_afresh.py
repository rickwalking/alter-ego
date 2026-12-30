"""A slide that only its voice holds is told afresh, with the facts it had.

Swapping words in a stiff text does not raise its score, so the correction may write new
sentences and a new title. An attempt that loses a name or a number of the slide, or brings
one that nobody gave, is not scored: the next one is told which.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.persona_slide_scoring import voice_text
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.application.services.carousel.slide_plan import planned_facts
from rag_backend.domain.constants.slide_fix import (
    ISSUE_FACTS_ADDED_MESSAGE,
    ISSUE_FACTS_CHANGED,
    ISSUE_FACTS_LOST_MESSAGE,
    ISSUE_VOICE_SCORE_LOW,
)
from rag_backend.domain.kept_facts import KnownFacts, changed_facts
from rag_backend.domain.models.prompt_scope import PromptScope


def told_afresh(target: SlideTarget, prompts: PromptScope) -> bool:
    """Whether the correction of ``target`` may tell the whole slide again."""
    codes = {issue.code for issue in target.issues}
    return prompts.tells_afresh and codes == {ISSUE_VOICE_SCORE_LOW}


def changed_facts_issue(
    target: SlideTarget, said: dict[str, object], state: Mapping[str, object]
) -> SlideIssue | None:
    """The names and numbers ``said`` lost or added; None when it kept them all."""
    known = KnownFacts((target.source, planned_facts(state, target.slide_index)))
    changes = changed_facts(voice_text(target.record), voice_text(said), known)
    told = (
        (ISSUE_FACTS_LOST_MESSAGE, changes.lost),
        (ISSUE_FACTS_ADDED_MESSAGE, changes.added),
    )
    messages = [
        message.format(facts=", ".join(facts)) for message, facts in told if facts
    ]
    if not messages:
        return None
    return SlideIssue(code=ISSUE_FACTS_CHANGED, message=". ".join(messages))


__all__ = ["changed_facts_issue", "told_afresh"]
