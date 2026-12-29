"""The model reads the texts next to what was told, and the runner keeps the result.

Gherkin: tests/features/told_story_ae0778.feature
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.agents.text_revision import TextRevisionAgent, story_check_prompt
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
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

pytestmark = pytest.mark.unit

_MADE_UP = "Eu errei nisso durante anos."
_HONEST = "Muita gente erra nisso."
_STORY = StoryToCheck(
    (SlideText(2, "pt", "body", _MADE_UP, 90),),
    ("Bolos", "Fui professora"),
    "- Um fato.",
    "Direta.",
)


# Scenario: The reader sees everything that was told
def test_the_prompt_holds_what_was_told() -> None:
    prompt = story_check_prompt(_STORY)
    assert _MADE_UP in prompt
    assert '"max": 90' in prompt
    assert "<contado>\nBolos\n\nFui professora\n</contado>" in prompt
    assert "- Um fato." in prompt
    assert "Leia o texto corrigido sozinho" in prompt
    assert "<autor>\nDireta.\n</autor>" in prompt
    assert "<autor>" not in story_check_prompt(replace(_STORY, voice=""))


async def test_the_model_answers_with_the_corrected_texts() -> None:
    entry = {"slide": 2, "language": "pt", "field": "body", "text": _HONEST}
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content=json.dumps({"changes": [entry]}))
    read = await TextRevisionAgent(llm).only_what_was_told(_STORY)
    assert read.changes == (SlideText(2, "pt", "body", _HONEST, 90),)


class _Reader:
    async def only_what_was_told(self, story: StoryToCheck) -> TextRevision:
        return TextRevision(
            tuple(
                replace(each, text=_HONEST)
                for each in story.texts
                if each.text == _MADE_UP or "insight 2" in each.text
            )
        )


class _Writer:
    async def revise_texts(self, request: TextRevisionRequest) -> TextRevision:
        body = next(each for each in request.texts if each.place == (3, "pt", "body"))
        return TextRevision((replace(body, text=_MADE_UP),), "Feito.")


# Scenario: An invented memory is taken out before anybody reads it
# Scenario: A changed text is read before it is kept
async def test_drafts_and_changes_reach_the_person_corrected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(GENERATE_TARGET, drafter := DraftingModel())
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="Agentes", audience="devs", brief="b", sources=[]
            ),
            slide_draft_retry=drafter.retry,
            text_reviser=_Writer(),
            story_checker=_Reader(),
        )
    )
    engine = CarouselWorkflowEngine(
        checkpointer=InMemorySaver(), artifact_runner=runner
    )
    await park_at_content(engine)
    state = await state_of(engine)
    assert state["slide_drafts"][1]["draft_text"] == _HONEST
    first = cast(dict[str, object], localized_slide(state, 2)["presentation_pt"])
    assert first["body"] == _HONEST

    await review(engine, Review(REVIEW_ACTION_REVISE, "Muda o slide 3"))

    changed = localized_slide(await state_of(engine), 3)["presentation_pt"]
    assert cast(dict[str, object], changed)["body"] == _HONEST
