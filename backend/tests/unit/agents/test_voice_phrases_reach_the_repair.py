"""The gate repair gets the phrases of the carousel's own persona.

Gherkin: tests/features/voice_phrases_translated_ae0798.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from unittest.mock import MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.persona_slide_scoring import (
    SlideVoiceScoring,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.domain.models.persona import PersonaProfile
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    DraftingModel,
    park_at_content,
)

pytestmark = pytest.mark.unit

_RUNNER = "rag_backend.application.services.carousel.phase_artifact_runner"


# Scenario: The phrases are those of the voice
@pytest.mark.parametrize(
    ("persona", "phrases"),
    [
        (PersonaProfile(name="Voz", preferred_phrases=["gente"]), ("gente",)),
        (None, ()),
    ],
)
async def test_the_persona_gives_the_phrases(
    monkeypatch: pytest.MonkeyPatch,
    persona: PersonaProfile | None,
    phrases: tuple[str, ...],
) -> None:
    seen: list[GateRepairContext] = []

    async def repair(
        _state: Mapping[str, object],
        _updates: Mapping[str, object],
        context: GateRepairContext,
    ) -> dict[str, object]:
        seen.append(context)
        return {}

    async def scored(_scoring: SlideVoiceScoring) -> dict[str, object]:
        return {}

    model = DraftingModel()
    monkeypatch.setattr(GENERATE_TARGET, model)
    monkeypatch.setattr(f"{_RUNNER}.repair_blocked_content_gate", repair)
    monkeypatch.setattr(f"{_RUNNER}.score_slide_voices", scored)
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="Bolo", audience="todos", brief="b", sources=[], persona=persona
            ),
            slide_draft_retry=model.retry,
        )
    )
    await park_at_content(
        CarouselWorkflowEngine(checkpointer=InMemorySaver(), artifact_runner=runner)
    )
    assert seen[0].compare
    assert {each.phrases for each in seen} == {phrases}
