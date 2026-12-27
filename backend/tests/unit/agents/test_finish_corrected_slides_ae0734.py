"""An approval is of the words sent with it, in a studio without legal rules too.

Gherkin: tests/features/finish_corrected_slides_ae0734.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from typing import cast
from unittest.mock import MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow_engine import CarouselWorkflowEngine
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PRESENTATION_VALIDATION_BLOCKED,
    PHASE_CONTENT,
    PHASE_DESIGN,
    REVIEW_ACTION_APPROVE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    PROJECT_ID,
    DraftingModel,
    Review,
    edited_slide,
    localized_slide,
    outline,
    review,
    state_of,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_PT = ("Só uma parte gerou valor.", "O resto parou no piloto.")
_EN = ("Only a part gave value.", "The rest stopped at the pilot.")


def _say(slide: dict[str, object], english: tuple[str, ...]) -> None:
    """Two points on the slide in Portuguese, and ``english`` in English."""
    for language, texts in {"presentation_pt": _PT, "presentation_en": english}.items():
        cast(dict[str, object], slide[language])["features"] = [
            {"icon_name": "target", "title": f"{number}", "body": text}
            for number, text in enumerate(texts, start=1)
        ]


@pytest.fixture(autouse=True)
def _drafts(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(GENERATE_TARGET, DraftingModel())
    yield


async def _held() -> CarouselWorkflowEngine:
    """A carousel at its content review, whose slide 3 lacks a point in English."""
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="Agentes", audience="devs", brief="b", sources=[]
            ),
        )
    )
    engine = CarouselWorkflowEngine(
        checkpointer=InMemorySaver(), artifact_runner=runner
    )
    await engine.start(
        PROJECT_ID,
        {"topic": "Agentes"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
        outline=outline(),
    )
    for _ in range(2):
        await engine.resume(PROJECT_ID, {"action": REVIEW_ACTION_APPROVE})
    state = await state_of(engine)
    slides = deepcopy(state["localized_slides"])
    held = localized_slide({**state, "localized_slides": slides}, 3)
    _say(held, _EN[:1])
    await engine.update_state(PROJECT_ID, {"localized_slides": slides})
    return engine


async def _approve_with(
    engine: CarouselWorkflowEngine, english: tuple[str, ...]
) -> None:
    slide = edited_slide(await state_of(engine), 3)
    _say(slide, english)
    sent = {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: [slide]}
    await review(engine, Review(action=REVIEW_ACTION_APPROVE, structured=sent))


async def test_a_corrected_slide_goes_on() -> None:
    # Scenario: A corrected slide goes on
    engine = await _held()

    await _approve_with(engine, _EN)

    state = await state_of(engine)
    shown = cast(dict[str, object], localized_slide(state, 3)["presentation_en"])
    points = cast(list[dict[str, str]], shown["features"])
    assert [point["body"] for point in points] == list(_EN)
    assert state["current_phase"] == PHASE_DESIGN


async def test_a_slide_still_wrong_is_held() -> None:
    # Scenario: A slide that is still wrong is held
    engine = await _held()

    with pytest.raises(ValueError, match=ERR_PRESENTATION_VALIDATION_BLOCKED):
        await _approve_with(engine, _EN[:1])

    assert (await state_of(engine))["current_phase"] == PHASE_CONTENT
