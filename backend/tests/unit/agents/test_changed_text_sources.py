"""Texts changed after they were written have true source lines too.

Gherkin: tests/features/real_sources_ae0782.feature

Real engine and real artifact runner; the drafting model, the writer who changes texts
and the reader of the story check are fakes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast
from unittest.mock import MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import REVIEW_ACTION_REVISE
from rag_backend.domain.models.text_revision import (
    SlideText,
    TextRevision,
    TextRevisionRequest,
)
from rag_backend.domain.models.told_story import StoryToCheck
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    DraftingModel,
    Review,
    localized_slide,
    park_at_content,
    review,
    state_of,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_INVENTED = "Fonte: conteúdo fornecido, 28/12/2026"
_BY_HAND = "Fonte: IBGE"
_SLIDE = 2


@dataclass
class _Writer:
    """Answers every wish with ``text`` on one slide."""

    text: str

    async def revise_texts(self, _request: TextRevisionRequest) -> TextRevision:
        return TextRevision((SlideText(_SLIDE, "pt", "body", self.text),), "Feito.")


class _Reader:
    """Corrects the text of one slide and adds a source nobody gave."""

    async def only_what_was_told(self, story: StoryToCheck) -> TextRevision:
        return TextRevision(
            tuple(
                SlideText(each.slide, "pt", each.path, f"Corrigido.\n{_INVENTED}")
                for each in story.texts
                if (each.slide, each.path) == (_SLIDE, "draft_text")
            )
        )


async def _parked(
    monkeypatch: pytest.MonkeyPatch,
    writer: _Writer | None = None,
    reader: _Reader | None = None,
) -> CarouselWorkflowEngine:
    drafter = DraftingModel()
    monkeypatch.setattr(GENERATE_TARGET, drafter)
    given = EditorialWorkflowStartInput(
        topic="Agentes", audience="devs", brief="Um texto meu", sources=[]
    )
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=given,
            slide_draft_retry=drafter.retry,
            text_reviser=writer,
            story_checker=reader,
        )
    )
    engine = CarouselWorkflowEngine(
        checkpointer=InMemorySaver(), artifact_runner=runner
    )
    await park_at_content(engine)
    return engine


def _body(state: CarouselWorkflowState) -> object:
    slide = localized_slide(state, _SLIDE)
    return cast(dict[str, object], slide["presentation_pt"])["body"]


async def test_a_wish_adds_no_invented_source(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: A text a person asks to change keeps true sources"""
    engine = await _parked(monkeypatch, _Writer(f"Outro texto.\n{_INVENTED}"))
    await review(engine, Review(REVIEW_ACTION_REVISE, "Muda o slide 2", None))
    assert _body(await state_of(engine)) == "Outro texto."


async def test_a_source_written_by_hand_stays(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: A source a person wrote on the slide stays when its text is changed"""
    writer = _Writer(f"Outro texto.\n{_BY_HAND}")
    engine = await _parked(monkeypatch, writer)
    first = Review(REVIEW_ACTION_REVISE, "No slide 2 cite a fonte IBGE", None)
    await review(engine, first)
    writer.text = f"Mais curto.\n{_BY_HAND}"
    await review(engine, Review(REVIEW_ACTION_REVISE, "Encurte o slide 2", None))
    assert _body(await state_of(engine)) == f"Mais curto.\n{_BY_HAND}"


async def test_the_story_check_adds_no_invented_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scenario: A text corrected by the story check has true sources"""
    engine = await _parked(monkeypatch, reader=_Reader())
    state = await state_of(engine)
    assert state["slide_drafts"][_SLIDE - 1]["draft_text"] == "Corrigido."
