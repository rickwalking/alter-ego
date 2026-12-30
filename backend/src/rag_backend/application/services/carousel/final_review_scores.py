"""The scores of a company's carousel hold its final approval.

The drafts are scored in the content step, and people change texts after it. So the
Portuguese text the slides draw is scored when the images are approved, and again when
an approval brings another text. A score below its minimum, or no score at all, holds
the approval.
After two failed rounds a person may approve the scored text with a written reason. A
personal carousel, and a deck without a rubric, are never scored or held here.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import cast
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.carousel_rubric_step import (
    CarouselRubricStep,
    RubricScoreInput,
    content_hash,
)
from rag_backend.application.services.carousel.claims_gate import cited_passages
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_INDEX_KEY,
)
from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
    load_carousel_slides,
)
from rag_backend.application.services.carousel.final_review_avatar import (
    ReviewDecision,
)
from rag_backend.application.services.carousel.final_review_rounds import (
    ScoredText,
    after_round,
    approval_record,
    earlier_review,
    given_reason,
    rounds_ended,
    takes_reason,
    with_rounds,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    merge_localized_slide_edits,
)
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.etiqueta import (
    DrawnText,
    drawn_words,
)
from rag_backend.application.services.carousel_template.families.drawn_words import (
    family_words,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
    drawn_template,
    family_of,
)
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.carousel_rubric import (
    ERR_RUBRIC_SCORE_TOO_LOW,
    LOG_EVENT_FINAL_APPROVAL_HELD,
    STATE_KEY_CONTENT_HASH,
    STATE_KEY_NOT_SCORED,
    STATE_KEY_RUBRIC_SCORES,
)
from rag_backend.domain.constants.final_review_rounds import (
    LOG_EVENT_APPROVED_WITH_REASON,
    SCORES_APPROVED_WITH_KEY,
    STATE_FIELD_REVIEW_ROUNDS,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_rubric import CarouselRubric
from rag_backend.domain.slide_objects import VISUAL_KEY, label_texts
from rag_backend.modules.editorial.public import CarouselRubricAcl
from rag_backend.modules.studio_team import carousel_notes

logger = structlog.get_logger(__name__)

Record = Mapping[str, object]
_SLIDE_TYPE = "slide_type"
_STATS, _STAT_TEXTS = "stats", ("value", "label", "detail")
_CRITERIA, _PASSED = "criteria", "passed"


@dataclass(frozen=True)
class FinalScores:
    """What to store in the workflow, and whether the approval has to wait."""

    updates: dict[str, object] = field(default_factory=dict)
    held: bool = False


@dataclass(frozen=True)
class _SavedDeck:
    """A company's carousel as it is saved, with the rubric it must pass."""

    project: CarouselProject
    rubric: CarouselRubric
    records: list[dict[str, object]]

    @property
    def text(self) -> str:
        """The slides as one text, slide by slide, for the judge; lists say so."""
        return "\n\n".join(
            f"Slide {number}{_list_mark(slide.points)}: {_joined(slide)}"
            for number, slide in self._slides.items()
        )

    @property
    def round_text(self) -> ScoredText:
        """The slides' words, one by one, for the rounds of the review."""
        words = {number: _joined(slide) for number, slide in self._slides.items()}
        return ScoredText(self.rubric, words)

    @property
    def _slides(self) -> Mapping[object, DrawnText]:
        """The text of every slide that has one, by its number."""
        if drawn_template(self.project) in {TEMPLATE_ETIQUETA, *FAMILIES}:
            return _drawn_words(self.project, self.records)
        return _saved_words(self.records)

    def holds(self, scores: object) -> bool:
        """Whether ``scores`` are of this text and one is below its minimum."""
        return self.is_scored_by(scores) and any(
            isinstance(each, Mapping) and not each.get(_PASSED)
            for each in _listed(as_dict(scores), _CRITERIA)
        )

    def is_scored_by(self, scores: object) -> bool:
        """Whether ``scores`` were given to this text under this rubric."""
        held = as_dict(scores) or {}
        return held.get(STATE_KEY_CONTENT_HASH) == content_hash(self.rubric, self.text)


def _list_mark(points: int) -> str:
    return f" (list of {points} points)" if points else ""


def _joined(slide: DrawnText) -> str:
    return "\n".join(slide.words)


def _listed(source: Record | None, key: str) -> list[object]:
    raw = (source or {}).get(key)
    return raw if isinstance(raw, list) else []


def _slide_texts(record: Record) -> Iterator[str]:
    """Every Portuguese text saved for a slide."""
    payload = as_dict(record.get(PRESENTATION_PT_KEY)) or {}
    for path in visible_paths(payload):
        yield text_at(payload, path)
    for stat in _listed(payload, _STATS):
        if isinstance(stat, Mapping):
            yield from (str(stat.get(name) or "") for name in _STAT_TEXTS)
    yield from label_texts(record.get(VISUAL_KEY), LANGUAGE_PT)


def _drawn_words(
    project: CarouselProject, records: Sequence[Record]
) -> dict[object, DrawnText]:
    """What each slide draws: a saved text no reader sees is not judged."""
    slides = [
        cast(
            SlideDict,
            {
                **(as_dict(record.get(PRESENTATION_PT_KEY)) or {}),
                "number": record.get(SLIDE_INDEX_KEY),
                "type": record.get(_SLIDE_TYPE),
                VISUAL_KEY: record.get(VISUAL_KEY),
            },
        )
        for record in records
    ]
    read = drawn_words if family_of(project) is None else family_words
    drawn = read(project, slides, LANGUAGE_PT)
    return {number: slide for number, slide in drawn.items() if slide.words}


def _saved_words(records: Sequence[Record]) -> dict[object, DrawnText]:
    """Every saved text of each slide, for a template that does not tell what it draws."""
    found: dict[object, DrawnText] = {}
    for record in records:
        lines = [text.strip() for text in _slide_texts(record) if text.strip()]
        if lines:
            found[record.get(SLIDE_INDEX_KEY)] = DrawnText(tuple(lines))
    return found


async def _saved_deck(db: AsyncSession | None, project_id: str) -> _SavedDeck | None:
    """The deck to score; None for a personal carousel or one without a rubric."""
    project = None if db is None else await load_carousel_project(db, project_id)
    if db is None or project is None:
        return None
    if project_prompts(project).pack == PROMPT_PACK_LEGACY:
        return None
    rubric = await CarouselRubricAcl(db).project_rubric(project_id)
    if rubric is None or not rubric.criteria:
        return None
    slides = await load_carousel_slides(db, UUID(project_id))
    return _SavedDeck(project, rubric, localized_from_slides(slides))


async def is_scored(db: AsyncSession, project_id: str) -> bool:
    """Whether the texts of this carousel need scores before an approval."""
    return await _saved_deck(db, project_id) is not None


async def changes_scored_text(
    db: AsyncSession, project_id: str, texts: tuple[Sequence[Record], Sequence[Record]]
) -> bool:
    """Whether the slides (before, after) differ in the text that is scored."""
    deck = await _saved_deck(db, project_id)
    if deck is None:
        return False
    before, after = (replace(deck, records=list(records)).text for records in texts)
    return before != after


def _held_as_scored(deck: _SavedDeck, state: Record) -> FinalScores:
    """The answer for a text already scored: its scores, or a person's reason."""
    scores = as_dict(state.get(STATE_KEY_RUBRIC_SCORES)) or {}
    if not deck.holds(scores):
        return FinalScores()
    if takes_reason(scores, given_reason(state)):
        record = approval_record(state, scores)
        logger.info(
            LOG_EVENT_APPROVED_WITH_REASON, project_id=str(state.get("project_id", ""))
        )
        return FinalScores({
            STATE_KEY_RUBRIC_SCORES: {**scores, SCORES_APPROVED_WITH_KEY: record},
            STATE_FIELD_REVIEW_ROUNDS: rounds_ended(state),
        })
    return FinalScores(_counted(deck, state, scores), held=True)


def _counted(deck: _SavedDeck, state: Record, scores: Record) -> dict[str, object]:
    """The scores of this text and the rounds with them in."""
    rounds = after_round(state, deck.round_text, scores)
    return {
        STATE_KEY_RUBRIC_SCORES: with_rounds(scores, rounds),
        STATE_FIELD_REVIEW_ROUNDS: rounds,
    }


async def score_final_text(step: CarouselRubricStep, state: Record) -> FinalScores:
    """Score the saved text, unless the scores held are already of that text."""
    project_id = str(state.get("project_id", ""))
    deck = await _saved_deck(step.db, project_id)
    if step.db is None or deck is None:
        return FinalScores()
    previous = state.get(STATE_KEY_RUBRIC_SCORES)
    if deck.is_scored_by(previous):
        return _held_as_scored(deck, state)
    notes = await carousel_notes(step.db, deck.project)
    updates = await step.score(
        RubricScoreInput(
            project_id=project_id,
            rubric=deck.rubric,
            slide_drafts=None,
            regenerated=True,
            previous_scores=previous,
            passages=cited_passages(state, deck.records),
            note=notes.review,
            final_text=deck.text,
            earlier=earlier_review(state, deck.round_text),
        )
    )
    scores = as_dict(updates.get(STATE_KEY_RUBRIC_SCORES)) or {}
    if not deck.is_scored_by(scores):
        updates, held = {STATE_KEY_RUBRIC_SCORES: {STATE_KEY_NOT_SCORED: True}}, True
    else:
        updates, held = _counted(deck, state, scores), deck.holds(scores)
    if held:
        logger.info(LOG_EVENT_FINAL_APPROVAL_HELD, project_id=project_id)
    return FinalScores(updates, held)


async def ensure_final_review_scores(
    db: AsyncSession | None, decision: ReviewDecision, state: Record
) -> None:
    """Raise ``ValueError`` when the text approved already has a score too low.

    A text not scored yet passes here: the approval itself scores it first. So does a
    person's reason, once two rounds failed.
    """
    if not decision.is_final_approve:
        return
    deck = await _saved_deck(db, decision.project_id)
    if deck is None:
        return
    records = merge_localized_slide_edits(deck.records, decision.edited)
    approved = replace(deck, records=records)
    scores = state.get(STATE_KEY_RUBRIC_SCORES)
    if approved.holds(scores) and not takes_reason(scores, decision.reason):
        raise ValueError(ERR_RUBRIC_SCORE_TOO_LOW)


__all__ = [
    "FinalScores",
    "Record",
    "changes_scored_text",
    "ensure_final_review_scores",
    "is_scored",
    "score_final_text",
]
