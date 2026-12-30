"""No text tells an experience the author never told.

The writer is asked not to invent, and still does. So its texts are read once more next
to everything the author told and the research found, before they are scored, translated
and turned into the article. Only the sentences that tell more than that change.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, replace
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    active_feedback_notes,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.known_facts import (
    known_facts,
    known_pages,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_slide_index,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
    with_text,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    SLIDE_DRAFT_TEXT_KEY,
)
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.models.text_revision import SlideText, TextRevision
from rag_backend.domain.models.told_story import StoryToCheck
from rag_backend.domain.run_work import WORK_CHECKING, RunWork, tell_work

logger = structlog.get_logger(__name__)

LOG_STORY_CORRECTED = "carousel_story_corrected"
LOG_STORY_NOT_CHECKED = "carousel_story_not_checked"
_DRAFT_PATHS = ("title", SLIDE_DRAFT_TEXT_KEY, "long_form_notes")


class StoryChecker(Protocol):
    """Whoever corrects texts that tell more than the author did."""

    async def only_what_was_told(self, story: StoryToCheck) -> TextRevision:
        """The texts that had to change."""
        ...


@dataclass(frozen=True, kw_only=True)
class StoryStep:
    """Who checks, and what is known about the author and the topic."""

    checker: StoryChecker | None
    told: tuple[str, ...] = ()
    facts: str = ""
    voice: str = ""
    hook: str = ""
    project_id: str = ""
    pages: tuple[SourcePage, ...] = ()


def story_step(
    checker: StoryChecker | None,
    state: Mapping[str, object],
    given: tuple[EditorialWorkflowStartInput, ContentModeBrief | None, str],
) -> StoryStep:
    """The step of one carousel; ``given`` is its input, its mode and its voice.

    What a person asked for in a note counts as told.
    """
    start, brief, voice = given
    own = (brief.thesis, brief.personal_proof) if brief else ()
    quotes = [f"{each.name}: {each.text_pt}" for each in brief.quotes] if brief else []
    notes = active_feedback_notes(state, PHASE_CONTENT)
    told = (start.topic, start.brief, *own, *notes)
    facts = known_facts(state)
    return StoryStep(
        checker=checker,
        told=tuple(each for each in told if each),
        facts="\n".join(each for each in (facts, *quotes) if each),
        voice=voice,
        hook=brief.hook_text if brief else "",
        project_id=str(state.get("project_id", "")),
        pages=known_pages(state),
    )


async def only_told(
    step: StoryStep, texts: tuple[SlideText, ...]
) -> tuple[SlideText, ...]:
    """The texts that tell more than was told, corrected.

    A check that fails holds nothing up: the texts still reach a person.
    """
    open_texts = tuple(each for each in texts if each.text.strip() != step.hook.strip())
    if step.checker is None or not open_texts:
        return ()
    await tell_work(RunWork(WORK_CHECKING))
    story = StoryToCheck(
        open_texts, step.told, step.facts, step.voice, pages=step.pages
    )
    try:
        found = (await step.checker.only_what_was_told(story)).changes
    except Exception as exc:
        logger.warning(
            LOG_STORY_NOT_CHECKED,
            project_id=step.project_id,
            error=type(exc).__name__,
        )
        return ()
    if found:
        logger.info(
            LOG_STORY_CORRECTED,
            project_id=step.project_id,
            places=[f"{each.slide}:{each.language}:{each.path}" for each in found],
        )
    return found


def _texts_of(index: int, draft: Mapping[str, object]) -> list[SlideText]:
    paths = dict.fromkeys((*_DRAFT_PATHS, *visible_paths(draft)))
    written = ((path, text_at(draft, path)) for path in paths)
    return [
        SlideText(index, LANGUAGE_PT, path, text)
        for path, text in written
        if text.strip()
    ]


async def told_drafts(
    step: StoryStep, drafts: list[object], scope: Collection[int] | None
) -> list[object]:
    """The fresh drafts with nothing made up; ``scope`` names them, None is all."""
    placed = [
        (resolve_slide_index(each, position), each)
        for position, each in enumerate(drafts, start=1)
        if isinstance(each, dict)
    ]
    texts = [
        text
        for index, draft in placed
        if scope is None or index in scope
        for text in _texts_of(index, draft)
    ]
    corrected = await only_told(step, tuple(texts))
    if not corrected:
        return drafts
    by_index = dict(placed)
    for each in corrected:
        by_index[each.slide] = with_text(by_index[each.slide], each.path, each.text)
    return [
        by_index[resolve_slide_index(each, position)]
        if isinstance(each, dict)
        else each
        for position, each in enumerate(drafts, start=1)
    ]


async def told_revision(step: StoryStep, revision: TextRevision) -> TextRevision:
    """What the writer changed on request, with nothing made up in it."""
    corrected = {each.place: each for each in await only_told(step, revision.changes)}
    changes = tuple(corrected.get(each.place, each) for each in revision.changes)
    return replace(revision, changes=changes)


__all__ = [
    "StoryChecker",
    "StoryStep",
    "only_told",
    "story_step",
    "told_drafts",
    "told_revision",
]
