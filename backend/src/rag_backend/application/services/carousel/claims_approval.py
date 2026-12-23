"""What an approval approves on a deck with claim rules, and which scores hold it.

A person who rewrites a slide of a company's carousel answers for its words, so its
voice score does not hold the approval. The slide's score entry keeps the fingerprint
of that text: once the slide says something else, its score holds again. The claim,
wording and format rules are not touched. A deck without claim rules is never marked.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from rag_backend.application.services.carousel.persona_slide_scoring import (
    text_fingerprint,
    voice_text,
)
from rag_backend.application.services.carousel.presentation_review import (
    WORKFLOW_STATE_LOCALIZED_SLIDES_KEY,
    resolve_presentation_review_from_state,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_SOURCE_AUTOPILOT,
    STRUCTURED_FEEDBACK_SOURCE_KEY,
)
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.constants.slide_fix import PERSONA_SCORE_SLIDE_KEY
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_PERSONA_SCORES,
    STATE_FIELD_SLIDE_INDEX,
)

_EMPHASIS_MARK = "**"


def _scores(state: Mapping[str, object]) -> dict[str, object]:
    raw = state.get(STATE_FIELD_PERSONA_SCORES)
    return dict(raw) if isinstance(raw, Mapping) else {}


def _texts(slides: object) -> dict[str, str]:
    """The judged text of every localized slide, by its score key."""
    found = slides if isinstance(slides, list) else []
    return {
        PERSONA_SCORE_SLIDE_KEY.format(index=slide.get(STATE_FIELD_SLIDE_INDEX)): (
            voice_text(slide)
        )
        for slide in found
        if isinstance(slide, Mapping)
    }


def _current_texts(state: Mapping[str, object]) -> dict[str, str]:
    review = resolve_presentation_review_from_state(state)
    return _texts(review.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY))


def _words(text: str) -> list[str]:
    return text.replace(_EMPHASIS_MARK, "").split()


def written_by_person(state: Mapping[str, object]) -> frozenset[str]:
    """The score keys of the slides that still show the text a person wrote."""
    marks = {
        key: entry.get(PERSON_TEXT_KEY)
        for key, entry in _scores(state).items()
        if isinstance(entry, Mapping) and entry.get(PERSON_TEXT_KEY)
    }
    if not marks:
        return frozenset()
    texts = _current_texts(state)
    return frozenset(
        key
        for key, mark in marks.items()
        if key in texts and text_fingerprint(texts[key]) == mark
    )


def held_scores(state: Mapping[str, object]) -> dict[str, object]:
    """The scores that can hold the approval: all but those of a person's text."""
    ours = written_by_person(state)
    return {key: entry for key, entry in _scores(state).items() if key not in ours}


def person_marks(
    state: Mapping[str, object],
    feedback: Mapping[str, object],
    updates: Mapping[str, object],
) -> dict[str, object]:
    """The scores of a content review after its slide edits, ready to merge.

    ``updates`` are the edits of ``feedback`` applied to ``state``. Each slide whose
    Portuguese words a person changed is marked. New bold or spacing alone is no
    rewrite; on a text a person wrote before, the mark follows it.
    """
    source = feedback.get(STRUCTURED_FEEDBACK_SOURCE_KEY)
    if not state.get(STATE_FIELD_CLAIM_RULES) or source == FEEDBACK_SOURCE_AUTOPILOT:
        return {}
    before = _current_texts(state)
    ours = written_by_person(state)
    scores = _scores(state)
    for key, text in _texts(updates.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)).items():
        old = before.get(key, "")
        if text == old or (key not in ours and _words(text) == _words(old)):
            continue
        entry = scores.get(key)
        kept = dict(entry) if isinstance(entry, Mapping) else {}
        scores[key] = {**kept, PERSON_TEXT_KEY: text_fingerprint(text)}
    return {STATE_FIELD_PERSONA_SCORES: scores}


def deck_to_approve(
    prior: CarouselWorkflowState, feedback: Mapping[str, object] | None
) -> CarouselWorkflowState:
    """``prior`` with the edits sent along with the approval.

    A deck without claim rules is returned as it is.
    """
    sent = feedback or {}
    edited = sent.get(STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY)
    if not prior.get(STATE_FIELD_CLAIM_RULES) or not isinstance(edited, list):
        return prior
    slides = [each for each in edited if isinstance(each, dict)]
    if not slides:
        return prior
    updates = apply_localized_slide_edits(prior, slides)
    if prior.get("current_phase") == PHASE_CONTENT:
        updates.update(person_marks(prior, sent, updates))
    return cast(CarouselWorkflowState, {**prior, **updates})


__all__ = [
    "deck_to_approve",
    "held_scores",
    "person_marks",
    "written_by_person",
]
