"""A person's wish about the written texts: only what it is about changes.

A note of a person used to draft every slide again, or every slide it named. Now the
writer answers with the texts that change, in both languages, and tells the person what
it did. All texts are drafted again only when the person wants that.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Protocol

from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    active_feedback_notes,
    active_note_sources,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.copy_budget_limits import (
    LimitScope,
    field_limit,
    role_at,
)
from rag_backend.application.services.carousel.known_facts import (
    known_facts,
    known_pages,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
    with_text,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    slide_type_of,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel.source_settling import with_written
from rag_backend.application.services.carousel.story_check import (
    StoryStep,
    told_revision,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_SOURCE_HUMAN,
    OWNER_RETRY_NOTE_PREFIX,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_SLIDE_DRAFTS,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.text_revision import (
    SlideText,
    TextRevision,
    TextRevisionRequest,
)
from rag_backend.domain.round_answer import (
    RoundAnswer,
    RoundOutcome,
    answer_at,
    with_answer,
)
from rag_backend.domain.run_work import WORK_CHANGING, RunWork, tell_work
from rag_backend.domain.source_lines import SourceBook

_PAYLOADS = {LANGUAGE_PT: PRESENTATION_PT_KEY, LANGUAGE_EN: PRESENTATION_EN_KEY}
_SLIDE_TYPE = "slide_type"
_Slides = list[dict[str, object]]


class TextReviser(Protocol):
    """Whoever changes written texts the way a person asked."""

    async def revise_texts(self, request: TextRevisionRequest) -> TextRevision:
        """The texts that change, and what to tell the person."""
        ...


@dataclass(frozen=True, kw_only=True)
class TextWishStep:
    """What a round on the texts needs; without a reviser every note drafts again."""

    reviser: TextReviser | None
    topic: str
    voice: str
    brief: ContentModeBrief | None = None
    story: StoryStep | None = None
    book: SourceBook | None = None


def _wishes(state: Mapping[str, object]) -> list[str]:
    """What persons asked and no round used yet, oldest first."""
    notes = active_feedback_notes(state, PHASE_CONTENT)
    sources = active_note_sources(state, PHASE_CONTENT)
    return [
        note
        for note, source in zip(notes, sources, strict=True)
        if source == FEEDBACK_SOURCE_HUMAN
        and not note.startswith(OWNER_RETRY_NOTE_PREFIX)
    ]


def _slides(state: Mapping[str, object]) -> _Slides:
    raw = state.get(STATE_FIELD_LOCALIZED_SLIDES)
    return [each for each in raw if isinstance(each, dict)] if raw else []


def _texts_of(
    slide: Mapping[str, object], policy: CarouselPresentationPolicy | None
) -> list[SlideText]:
    """The written texts of one slide in each language, with their limits."""
    index = slide.get(STATE_FIELD_SLIDE_INDEX)
    if not isinstance(index, int):
        return []
    found = []
    for language, key in _PAYLOADS.items():
        payload = as_dict(slide.get(key)) or {}
        kind = slide_type_of(payload) or str(slide.get(_SLIDE_TYPE) or "")
        for path in visible_paths(payload):
            text = text_at(payload, path)
            if not text.strip():
                continue
            limit = policy and field_limit(
                {**payload, _SLIDE_TYPE: kind},
                path,
                (LimitScope(kind, role_at(policy, index), language), policy),
            )
            longest = limit.max_characters if limit else None
            found.append(SlideText(index, language, path, text, longest))
    return found


def _reached(
    wish: str, texts: tuple[SlideText, ...]
) -> tuple[frozenset[int], frozenset[int]]:
    """The slides a wish may reach, and the ones it names to be changed.

    Without a name it may reach every slide it does not protect.
    """
    read = read_named_slides([wish])
    every = frozenset(each.slide for each in texts)
    named = read.wanted & every
    return (named or every) - read.kept, named - read.kept


def _request(
    step: TextWishStep, state: Mapping[str, object], wishes: list[str]
) -> TextRevisionRequest:
    brief = step.brief
    policy = brief.policy if brief else None
    texts = tuple(text for slide in _slides(state) for text in _texts_of(slide, policy))
    told = (brief.thesis, brief.personal_proof) if brief else ()
    open_slides, named = _reached(wishes[-1], texts)
    return TextRevisionRequest(
        topic=step.topic,
        texts=texts,
        wish=wishes[-1],
        earlier=tuple(wishes[:-1]),
        open_slides=open_slides,
        named=named,
        unknown=read_named_slides([wishes[-1]]).missing(each.slide for each in texts),
        facts=known_facts(state),
        pages=known_pages(state),
        own_story="\n".join(each for each in told if each),
        voice=step.voice,
    )


def _with_changes(slides: _Slides, revision: TextRevision) -> _Slides:
    """The slides that change, with their new texts."""
    changed = {each.slide for each in revision.changes}
    edited = []
    for slide in slides:
        if slide.get(STATE_FIELD_SLIDE_INDEX) not in changed:
            continue
        updated = dict(slide)
        for each in revision.changes:
            key = _PAYLOADS[each.language]
            if each.slide == slide.get(STATE_FIELD_SLIDE_INDEX):
                payload = as_dict(updated.get(key)) or {}
                updated[key] = with_text(payload, each.path, each.text)
        edited.append(updated)
    return edited


def _with_true_sources(revision: TextRevision, book: SourceBook | None) -> TextRevision:
    """The changed texts with true source lines; a name the slides had may stay."""
    if book is None:
        return revision
    changes = tuple(
        replace(each, text=book.settle(each.text)) for each in revision.changes
    )
    return replace(revision, changes=changes)


def _answer(revision: TextRevision, request: TextRevisionRequest) -> RoundAnswer:
    """What came of it, with the named slides that did not change or do not exist.

    Words without a change or a refusal ask the person back.
    """
    slides = tuple(sorted({each.slide for each in revision.changes}))
    stayed = tuple(sorted(request.named.difference(slides))) if slides else ()
    if slides:
        partly = revision.refused or bool(stayed or request.unknown)
        outcome = RoundOutcome.PARTLY if partly else RoundOutcome.CHANGED
    else:
        asks = bool(revision.said) and not revision.refused
        outcome = RoundOutcome.QUESTION if asks else RoundOutcome.UNCHANGED
    return RoundAnswer(
        outcome=outcome,
        said=revision.said,
        slides=slides,
        stayed=stayed,
        unknown=request.unknown,
    )


def without_answer(state: Mapping[str, object]) -> dict[str, object]:
    """Forget what the writer said about an earlier round."""
    if not answer_at(state, PHASE_CONTENT):
        return {}
    return with_answer(state, PHASE_CONTENT, None)


async def texts_as_asked(
    step: TextWishStep, state: Mapping[str, object]
) -> dict[str, object] | None:
    """The updates of a round a person asked for; None when texts are drafted anew."""
    wishes, slides = _wishes(state), _slides(state)
    drafted = bool(slides) and bool(state.get(STATE_FIELD_SLIDE_DRAFTS))
    if step.reviser is None or not wishes or not drafted:
        return None
    request = _request(step, state, wishes)
    await tell_work(RunWork(WORK_CHANGING, slides=_told(request)))
    revision = await step.reviser.revise_texts(request)
    if revision.anew and not revision.changes:
        return None
    if step.story:
        revision = await told_revision(step.story, revision)
    revision = _with_true_sources(revision, with_written(step.book, slides))
    edited = _with_changes(slides, revision)
    updates = apply_localized_slide_edits(state, edited) if edited else {}
    return {
        **updates,
        **with_answer(state, PHASE_CONTENT, _answer(revision, request)),
    }


def _told(request: TextRevisionRequest) -> tuple[int, ...]:
    """The slides to name while the writer works; none when it may be any."""
    every = {each.slide for each in request.texts}
    limited = request.open_slides != every
    return tuple(sorted(request.open_slides)) if limited else ()


def changed_by(updates: Mapping[str, object]) -> frozenset[int]:
    """The slides the round changed."""
    raw = answer_at(updates, PHASE_CONTENT).get("slides")
    return frozenset(raw) if isinstance(raw, list) else frozenset()


__all__ = [
    "TextReviser",
    "TextWishStep",
    "changed_by",
    "texts_as_asked",
    "without_answer",
]
