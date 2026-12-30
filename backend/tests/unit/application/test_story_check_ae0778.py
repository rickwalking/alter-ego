"""Texts are read next to what the author told.

Gherkin: tests/features/told_story_ae0778.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from unittest.mock import MagicMock

import pytest
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.story_check import (
    LOG_STORY_CORRECTED,
    LOG_STORY_NOT_CHECKED,
    StoryStep,
    only_told,
    story_step,
    told_drafts,
    told_revision,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.models.news_quote import NewsQuote
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.models.text_revision import SlideText, TextRevision
from rag_backend.domain.models.told_story import StoryToCheck

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_MADE_UP = "Durante anos eu errei nisso."
_HONEST = "É fácil errar nisso."


@dataclass
class Reader:
    """Replaces the made-up sentence wherever it stands."""

    fails: bool = False
    read: list[StoryToCheck] = field(default_factory=list)

    async def only_what_was_told(self, story: StoryToCheck) -> TextRevision:
        self.read.append(story)
        if self.fails:
            raise TimeoutError
        return TextRevision(
            tuple(
                replace(each, text=each.text.replace(_MADE_UP, _HONEST))
                for each in story.texts
                if _MADE_UP in each.text
            )
        )


def _draft(index: int, text: str, **more: object) -> dict[str, object]:
    return {"slide_index": index, "title": f"Slide {index}", "draft_text": text, **more}


# Scenario: An invented memory is taken out before anybody reads it
# Scenario: The notes for the article are read too
async def test_only_the_made_up_sentence_changes() -> None:
    points = [{"title": "Um", "body": f"{_MADE_UP} Dois."}]
    drafts: list[object] = [
        _draft(1, "Uma promessa."),
        _draft(2, f"Comece. {_MADE_UP}", long_form_notes=_MADE_UP),
        "x",
        _draft(4, "Fim.", summary_points=points),
    ]
    with capture_logs() as logs:
        told = await told_drafts(StoryStep(checker=Reader()), drafts, None)
    assert told[0] == drafts[0]
    assert told[1] == _draft(2, f"Comece. {_HONEST}", long_form_notes=_HONEST)
    assert told[2] == "x"
    fixed = [{"title": "Um", "body": f"{_HONEST} Dois."}]
    assert told[3] == _draft(4, "Fim.", summary_points=fixed)
    (entry,) = logs
    assert entry["event"] == LOG_STORY_CORRECTED
    assert "2:pt:long_form_notes" in entry["places"]


async def test_texts_without_a_made_up_sentence_stay_the_same_objects() -> None:
    drafts: list[object] = [_draft(1, "Uma promessa.")]
    assert await told_drafts(StoryStep(checker=Reader()), drafts, None) is drafts


# Scenario: The opening the person picked stays
async def test_the_picked_opening_is_not_read() -> None:
    reader = Reader()
    drafts: list[object] = [_draft(1, "Texto.") | {"title": _MADE_UP}]
    step = StoryStep(checker=reader, hook=f" {_MADE_UP} ")
    assert await told_drafts(step, drafts, None) is drafts
    assert [each.path for each in reader.read[0].texts] == ["draft_text"]


# Scenario: Only the slides that were written again are read
async def test_only_the_slides_of_the_round_are_read() -> None:
    reader = Reader()
    drafts: list[object] = [_draft(1, _MADE_UP), _draft(2, _MADE_UP)]
    told = await told_drafts(StoryStep(checker=reader), drafts, {2})
    assert told == [drafts[0], _draft(2, _HONEST)]
    assert {each.slide for each in reader.read[0].texts} == {2}


# Scenario: A check that fails holds nothing up
async def test_a_failed_check_keeps_the_texts() -> None:
    texts = (SlideText(1, "pt", "body", _MADE_UP),)
    with capture_logs() as logs:
        assert await only_told(StoryStep(checker=Reader(fails=True)), texts) == ()
    assert [(each["event"], each["error"]) for each in logs] == [
        (LOG_STORY_NOT_CHECKED, "TimeoutError")
    ]


async def test_without_a_reader_or_texts_nothing_happens() -> None:
    reader = Reader()
    texts = (SlideText(1, "pt", "body", _MADE_UP),)
    assert await only_told(StoryStep(checker=None), texts) == ()
    assert await only_told(StoryStep(checker=reader), ()) == ()
    assert reader.read == []


# Scenario: A changed text is read before it is kept
async def test_a_changed_text_is_corrected_in_its_place() -> None:
    changes = (
        SlideText(2, "pt", "body", _MADE_UP),
        SlideText(2, "en", "body", "Another text."),
    )
    revision = TextRevision(changes, "Troquei.", refused=True)
    told = await told_revision(StoryStep(checker=Reader()), revision)
    assert [each.text for each in told.changes] == [_HONEST, "Another text."]
    assert (told.said, told.refused) == ("Troquei.", True)


# Scenario: What a person asked to say counts as told
# Scenario: The reader sees everything that was told
async def test_the_step_knows_what_was_told() -> None:
    quote = MagicMock(spec=NewsQuote, text_pt="Vai mudar.")
    quote.name = "Ana"
    brief = MagicMock(
        thesis="Uma tese",
        personal_proof="Fui professora",
        hook_text="H",
        quotes=(quote,),
    )
    start = EditorialWorkflowStartInput(
        topic="Bolos", audience="", brief="Conte do forno", sources=[]
    )
    state: dict[str, object] = {
        "project_id": "p1",
        "research_findings": [{"summary": "Um fato."}],
        "brief": {"sources": [{"content": "Uma página."}]},
        "phase_feedback": {PHASE_CONTENT: ["Diga que vendo bolos"]},
    }
    step = story_step(None, state, (start, brief, "Direta."))
    assert step.told == (
        "Bolos",
        "Conte do forno",
        "Uma tese",
        "Fui professora",
        "Diga que vendo bolos",
    )
    assert step.facts == "- Um fato.\nAna: Vai mudar."
    assert step.pages == (SourcePage(1, "Uma página."),)
    assert (step.voice, step.hook, step.project_id) == ("Direta.", "H", "p1")
    bare = story_step(None, {}, (start, None, ""))
    assert (bare.told, bare.facts, bare.hook) == (("Bolos", "Conte do forno"), "", "")
