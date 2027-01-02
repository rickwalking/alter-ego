"""What an approval approves, and which voice scores hold it.

A person who rewrites a slide answers for its words in every studio, so its voice
score does not hold the approval. Neither does the score of a last slide that draws no
word of its own. The slide's score entry keeps the fingerprint of
those words: once the slide says something else, its score holds again. The claim,
wording and format rules are not touched.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from rag_backend.application.services.carousel.persona_slide_scoring import (
    has_no_voice,
    person_mark,
    says_person_text,
    spoken_words,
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
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY, VOICE_MATCH_MIN_SCORE
from rag_backend.domain.constants.slide_fix import PERSONA_SCORE_SLIDE_KEY
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_PERSONA_SCORES,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.domain.persona_score import stored_overall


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


def written_by_person(state: Mapping[str, object]) -> frozenset[str]:
    """The score keys of the slides that still show the text a person wrote."""
    marked = {
        key: entry
        for key, entry in _scores(state).items()
        if isinstance(entry, Mapping) and entry.get(PERSON_TEXT_KEY)
    }
    if not marked:
        return frozenset()
    texts = _current_texts(state)
    return frozenset(
        key
        for key, entry in marked.items()
        if says_person_text(entry, texts.get(key, ""))
    )


def slides_to_rework(state: Mapping[str, object]) -> frozenset[int] | None:
    """The slides a step may shorten when it runs again on stored drafts.

    Not the ones a person wrote; None when there is none of those: the whole deck.
    """
    theirs = written_by_person(state)
    if not theirs:
        return None
    slides = state.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)
    return frozenset(
        index
        for slide in (slides if isinstance(slides, list) else [])
        if isinstance(slide, Mapping)
        and isinstance(index := slide.get(STATE_FIELD_SLIDE_INDEX), int)
        and PERSONA_SCORE_SLIDE_KEY.format(index=index) not in theirs
    )


def without_words(state: Mapping[str, object]) -> frozenset[str]:
    """The score keys of the last slides that draw no word written for them."""
    slides = resolve_presentation_review_from_state(state).get(
        WORKFLOW_STATE_LOCALIZED_SLIDES_KEY
    )
    return frozenset(
        PERSONA_SCORE_SLIDE_KEY.format(index=slide.get(STATE_FIELD_SLIDE_INDEX))
        for slide in (slides if isinstance(slides, list) else [])
        if isinstance(slide, Mapping) and has_no_voice(slide)
    )


def not_judged(state: Mapping[str, object]) -> frozenset[str]:
    """The score keys that hold nothing: a person's text, or no text at all."""
    return written_by_person(state) | without_words(state)


def held_scores(state: Mapping[str, object]) -> dict[str, object]:
    """The scores that can hold the approval: all but those not judged."""
    ours = not_judged(state)
    return {key: entry for key, entry in _scores(state).items() if key not in ours}


def slides_under_minimum(state: Mapping[str, object]) -> dict[int, int]:
    """The slides whose voice score holds the approval, with their scores."""
    held = held_scores(state)
    slides = state.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)
    low: dict[int, int] = {}
    for slide in slides if isinstance(slides, list) else []:
        index = slide.get(STATE_FIELD_SLIDE_INDEX)
        score = stored_overall(held.get(PERSONA_SCORE_SLIDE_KEY.format(index=index)))
        if isinstance(index, int) and score is not None:
            low |= {index: int(score)} if score < VOICE_MATCH_MIN_SCORE else {}
    return low


def page_scores(state: Mapping[str, object]) -> dict[str, object]:
    """The scores as the page reads them: a mark means the gate lets the slide by."""
    ours, silent = written_by_person(state), without_words(state)
    return {
        key: {name: value for name, value in entry.items() if name != PERSON_TEXT_KEY}
        if isinstance(entry, Mapping) and key not in ours
        else entry
        for key, entry in _scores(state).items()
        if key not in silent
    }


def person_marks(
    state: Mapping[str, object],
    feedback: Mapping[str, object],
    updates: Mapping[str, object],
) -> dict[str, object]:
    """The scores of a content review after its slide edits, ready to merge.

    ``updates`` are the edits of ``feedback`` applied to ``state``. Each slide whose
    Portuguese words a person changed is marked. New bold, punctuation or capitals
    are no rewrite. A submitted text comes sanitized, so the old one is compared as
    the sanitizer would leave it: what it strips is no rewrite either.
    """
    if feedback.get(STRUCTURED_FEEDBACK_SOURCE_KEY) == FEEDBACK_SOURCE_AUTOPILOT:
        return {}
    before = _current_texts(state)
    scores = _scores(state)
    for key, text in _texts(updates.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)).items():
        old = before.get(key, "")
        kept_words = (spoken_words(old), spoken_words(sanitize_edited_copy(old)))
        if spoken_words(text) in kept_words:
            continue
        entry = scores.get(key)
        kept = dict(entry) if isinstance(entry, Mapping) else {}
        scores[key] = {**kept, PERSON_TEXT_KEY: person_mark(text)}
    return {STATE_FIELD_PERSONA_SCORES: scores}


def deck_to_approve(
    prior: CarouselWorkflowState, feedback: Mapping[str, object] | None
) -> CarouselWorkflowState:
    """``prior`` with the edits sent along with the approval.

    An approval is of the words sent with it, on every deck: the words before the edits
    can be the ones a check holds.
    """
    sent = feedback or {}
    edited = sent.get(STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY)
    if not isinstance(edited, list):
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
    "not_judged",
    "page_scores",
    "person_marks",
    "slides_to_rework",
    "slides_under_minimum",
    "without_words",
    "written_by_person",
]
