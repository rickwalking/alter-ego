"""A person asks for other pictures: decide which slides are drawn again.

The slides a person ticked decide. Without ticks the designer reads the wish, and when
that fails the slide numbers in it count. A wish nobody could place draws nothing: the
person is asked which slides they mean.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.picture_wishes import (
    direction_of,
    joined,
    round_of,
    wishes_of,
    with_round,
    with_wishes,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_IMAGES,
    REVIEW_ACTION_REVISE,
    STRUCTURED_FEEDBACK_PICTURE_SLIDES_KEY,
    STRUCTURED_FEEDBACK_TARGET_PHASE_KEY,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_IMAGE_ASSETS,
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_SLIDE_DRAFTS,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.picture_wish import PictureWish, PictureWishToRead
from rag_backend.domain.picture_round import PictureRound
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer

logger = structlog.get_logger()

_PICTURE_NAME = "slide_"
_LOG_NOT_READ = "picture_wish_not_read"


class WishReader(Protocol):
    """Whoever reads what a person wants of the pictures."""

    async def read_picture_wish(self, request: PictureWishToRead) -> PictureWish: ...


def _slides_with_pictures(state: Mapping[str, object]) -> frozenset[int]:
    raw = state.get(STATE_FIELD_IMAGE_ASSETS)
    names = [Path(str(each)).stem for each in raw] if isinstance(raw, list) else []
    numbers = [name.removeprefix(_PICTURE_NAME) for name in names]
    return frozenset(int(number) for number in numbers if number.isdigit())


def _headings(state: Mapping[str, object]) -> dict[int, str]:
    """The heading of every slide of the carousel."""
    raw = state.get(STATE_FIELD_LOCALIZED_SLIDES)
    slides = (
        [each for each in raw if isinstance(each, dict)]
        if isinstance(raw, list)
        else []
    )
    found: dict[int, str] = {}
    for position, slide in enumerate(slides, 1):
        number = slide.get(STATE_FIELD_SLIDE_INDEX)
        texts = slide.get("presentation_pt")
        heading = texts.get("heading") if isinstance(texts, dict) else ""
        found[number if isinstance(number, int) else position] = str(heading or "")
    return found


def _slides_of(state: Mapping[str, object]) -> dict[int, str]:
    """The headings of the slides that have a picture."""
    found, drawn = _headings(state), _slides_with_pictures(state)
    return {n: heading for n, heading in found.items() if not drawn or n in drawn}


def _scenes_of(state: Mapping[str, object]) -> dict[int, str]:
    """What each picture was planned to show."""
    raw = state.get(STATE_FIELD_SLIDE_DRAFTS)
    drafts = raw if isinstance(raw, list) else []
    return {
        number: str(draft.get("image_prompt") or "")
        for draft in drafts
        if isinstance(draft, dict)
        and isinstance(number := draft.get(STATE_FIELD_SLIDE_INDEX), int)
    }


def _by_numbers(request: PictureWishToRead) -> PictureWish:
    """The wish as it was typed, at the slides whose numbers it gives."""
    named = read_named_slides([request.wish])
    slides = request.chosen or (named.wanted & set(request.slides))
    return PictureWish(
        pictures={n: joined(request.known.get(n), request.wish) for n in slides}
    )


def _for_the_ticked(request: PictureWishToRead, read: PictureWish) -> PictureWish:
    """``read`` for the ticked slides only, each of which gets its picture.

    Words about other slides than the ticked ones are asked about, and nothing is drawn.
    """
    if read.said and not read.pictures:
        return read
    typed = _by_numbers(request).pictures
    pictures = {n: read.pictures.get(n) or typed[n] for n in request.chosen}
    return PictureWish(pictures=pictures, said=read.said, misplaced=read.misplaced)


async def _read(reader: WishReader, request: PictureWishToRead) -> PictureWish:
    try:
        read = await reader.read_picture_wish(request)
    except Exception:
        logger.warning(_LOG_NOT_READ, exc_info=True)
        return _by_numbers(request)
    return _for_the_ticked(request, read) if request.chosen else read


def _answer(wish: PictureWish, unknown: tuple[int, ...]) -> RoundAnswer:
    outcome = RoundOutcome.QUESTION
    if wish.pictures:
        partly = bool(wish.said or unknown)
        outcome = RoundOutcome.PARTLY if partly else RoundOutcome.CHANGED
    return RoundAnswer(
        outcome=outcome,
        said=wish.said,
        slides=tuple(sorted(wish.pictures)),
        unknown=unknown,
    )


def _ticked(params: ResumeWorkflowInput) -> frozenset[int]:
    raw = (params.structured_feedback or {}).get(STRUCTURED_FEEDBACK_PICTURE_SLIDES_KEY)
    return frozenset(raw) if isinstance(raw, list) else frozenset()


def _wish_of(params: ResumeWorkflowInput) -> str:
    """What is asked of the pictures; empty for a decision or a wish about the texts."""
    target = (params.structured_feedback or {}).get(
        STRUCTURED_FEEDBACK_TARGET_PHASE_KEY, PHASE_IMAGES
    )
    if params.action != REVIEW_ACTION_REVISE or target != PHASE_IMAGES:
        return ""
    return (params.feedback or "").strip()


class DrawnProject(Protocol):
    """The row that holds what the pictures are drawn with."""

    custom_visual_details: str | None


def reviews_pictures(state: Mapping[str, object] | None) -> bool:
    """Whether the carousel waits for a decision on its pictures."""
    return str((state or {}).get("current_phase", "")) == PHASE_IMAGES


async def decide_pictures(
    reader: WishReader,
    decision: tuple[ResumeWorkflowInput, Mapping[str, object]],
    project: DrawnProject,
) -> dict[str, object]:
    """Store what a decision on the pictures asks for; what the state says about it.

    It is stored before the graph runs again, because the image step reads the project.
    Any other decision ends the round.
    """
    params, prior = decision
    note = _wish_of(params)
    details = project.custom_visual_details
    if not note:
        if round_of(details) is not None:
            project.custom_visual_details = with_round(details, None)
        return with_answer(prior, PHASE_IMAGES, None)
    slides, ticked = _slides_of(prior), _ticked(params)
    request = PictureWishToRead(
        wish=note,
        slides=slides,
        known=wishes_of(details),
        chosen=ticked & set(slides),
        scenes=_scenes_of(prior),
        direction=direction_of(details),
    )
    nothing_to_draw = bool(ticked) and not request.chosen
    wish = PictureWish() if nothing_to_draw else await _read(reader, request)
    drawn = PictureRound.of(wish.pictures)
    project.custom_visual_details = with_round(with_wishes(details, wish), drawn)
    unknown = read_named_slides([note]).missing(_headings(prior))
    return with_answer(prior, PHASE_IMAGES, _answer(wish, unknown))


__all__ = ["DrawnProject", "WishReader", "decide_pictures", "reviews_pictures"]
