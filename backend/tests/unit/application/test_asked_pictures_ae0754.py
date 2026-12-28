"""Asking for one picture: rounds, prompts, services and the files of a version.

Gherkin: tests/features/asked_pictures_ae0754.feature
"""

from __future__ import annotations

import asyncio
import base64
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from rag_backend.api.schemas.slide_picture_request import PictureStyle
from rag_backend.application.services.carousel.artifact_build_support import (
    populate_staging,
)
from rag_backend.application.services.carousel.editorial_workflow_feedback import (
    give_back_question_round,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel import VALID_IMAGE_STYLES
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
)
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer
from rag_backend.infrastructure.external.openai_image import OpenAIImageService
from rag_backend.modules.image_bridge.application.fallback_image_service import (
    FallbackImageConfig,
    FallbackImageService,
)
from rag_backend.modules.slide_editor.application import picture_requests
from rag_backend.modules.slide_editor.application.picture_requests import PictureRun
from rag_backend.modules.slide_editor.constants import PictureMode, RequestState
from rag_backend.modules.slide_editor.domain.picture_request import (
    PictureRequest,
    PictureStep,
    SlideWish,
    WishReading,
)
from rag_backend.modules.slide_editor.infrastructure.picture_designer import (
    parse_reading,
    wish_prompt,
)

pytestmark = pytest.mark.unit

_WISH = SlideWish(
    wish="sem o homem",
    texts=("Durma bem",),
    shows="Um quarto",
    direction="Cores frias.",
    can_change=True,
    style="photo_editorial",
)


def _state(phase: str, outcome: RoundOutcome, rounds: int) -> CarouselWorkflowState:
    state = {"current_phase": phase, "revision_count": {phase: rounds}}
    answered = with_answer(state, phase, RoundAnswer(outcome=outcome, said="?"))
    return cast(CarouselWorkflowState, {**state, **answered})


def _round(**more: object) -> ResumeWorkflowInput:
    given: dict[str, object] = {
        "project_id": "p",
        "action": "revise",
        "reviewer_id": "r",
        **more,
    }
    return ResumeWorkflowInput(**given)


async def _counted(
    params: ResumeWorkflowInput, phase: str, outcome: RoundOutcome
) -> tuple[object, AsyncMock]:
    engine = AsyncMock()
    prior = _state(phase, RoundOutcome.CHANGED, 1)
    state = await give_back_question_round(
        engine, params, (prior, _state(phase, outcome, 2))
    )
    return state["revision_count"], engine


# Scenario: An agent only asks back
@pytest.mark.parametrize("phase", [PHASE_RESEARCH, PHASE_OUTLINE, PHASE_IMAGES])
async def test_a_question_gives_the_round_back(phase: str) -> None:
    counted, engine = await _counted(_round(), phase, RoundOutcome.QUESTION)
    assert counted == {phase: 1}
    engine.update_state.assert_awaited_once_with("p", {"revision_count": {phase: 1}})


# Scenario: An agent only asks back
@pytest.mark.parametrize(
    ("params", "outcome"),
    [
        (_round(), RoundOutcome.CHANGED),
        (_round(action="approve"), RoundOutcome.QUESTION),
        (
            _round(structured_feedback={"feedback_source": "autopilot"}),
            RoundOutcome.QUESTION,
        ),
        (
            _round(structured_feedback={"target_phase": "content"}),
            RoundOutcome.QUESTION,
        ),
    ],
)
async def test_every_other_round_counts(
    params: ResumeWorkflowInput, outcome: RoundOutcome
) -> None:
    counted, engine = await _counted(params, PHASE_IMAGES, outcome)
    assert counted == {PHASE_IMAGES: 2}
    engine.update_state.assert_not_awaited()


def test_a_reading_needs_a_scene_or_a_question() -> None:
    read = parse_reading(json.dumps({"mode": "edit", "scene": " a\n b ", "said": 1}))
    assert read == WishReading(PictureMode.EDIT, "a b", "")
    asked = parse_reading(json.dumps({"mode": "ask", "scene": "x", "said": "Qual?"}))
    assert asked == WishReading(None, said="Qual?")
    without_words = json.dumps({"mode": "ask", "said": " "})
    for bad in ("nothing", without_words, '{"mode": "new"}', '{"mode": "x"}'):
        with pytest.raises(ValueError, match="JSON"):
            parse_reading(bad)
    with pytest.raises(TypeError):
        parse_reading("[]")


def test_the_reader_sees_the_slide_and_the_present_picture() -> None:
    prompt = wish_prompt(_WISH)
    for each in ("sem o homem", "Durma bem", "Um quarto", "Cores frias.", "Fotografia"):
        assert each in prompt


def test_the_styles_are_the_ones_of_a_carousel() -> None:
    assert {style.value for style in PictureStyle} == set(VALID_IMAGE_STYLES)


def _edit(source: Path) -> PictureEdit:
    return PictureEdit(
        job_id=uuid4(), project_id="p", prompt="x", source=source, size="1024x1536"
    )


# Scenario: The first image service fails
async def test_the_other_service_changes_the_picture(tmp_path: Path) -> None:
    client = MagicMock()
    entry = SimpleNamespace(b64_json=base64.b64encode(b"new").decode())
    client.images.edit.return_value = SimpleNamespace(data=[entry])
    openai = OpenAIImageService(api_key="sk-test")
    openai._client = client
    bridge = MagicMock(edit_picture=AsyncMock(side_effect=RuntimeError("expired")))
    service = FallbackImageService(
        FallbackImageConfig(primary=bridge, fallback=openai, fallback_enabled=True)
    )
    edit = _edit(tmp_path / "slide_3.jpg")

    assert await service.edit_picture(edit) == b"new"
    client.images.edit.assert_called_once_with(
        model="gpt-image-2", image=edit.source, prompt="x", size="1024x1536", n=1
    )


def _run(designer: object, log: object) -> PictureRun:
    now = datetime.now(UTC)
    request = PictureRequest(
        id=uuid4(),
        project_id="p",
        slide_index=3,
        user_id="u",
        state=RequestState.READING,
        wish="x",
        style="cinematic",
        created_at=now,
        beat_at=now,
    )
    return PictureRun(request, _WISH, designer, log)


# Scenario: The picture cannot be drawn
async def test_a_run_shows_life_and_ends_when_it_takes_too_long(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(picture_requests, "PICTURE_BEAT_SECONDS", 0.01)
    monkeypatch.setattr(picture_requests, "PICTURE_TOTAL_SECONDS", 0.1)

    async def _forever(*_: object) -> str:
        await asyncio.sleep(60)
        return ""

    log = AsyncMock()
    log.beat.side_effect = [OSError("no database"), *[None] * 50]
    reading = WishReading(PictureMode.NEW, "Uma janela")
    designer = SimpleNamespace(read=AsyncMock(return_value=reading), draw=_forever)
    run = _run(designer, log)
    await run.run()
    assert log.beat.await_count >= 2
    failed = PictureStep(state=RequestState.FAILED, problem="not_drawn")
    log.step.assert_awaited_with(run.request.id, failed)


# Scenario: The server restarts meanwhile
async def test_a_request_that_already_ended_is_not_drawn() -> None:
    log = AsyncMock(step=AsyncMock(return_value=False))
    reading = WishReading(PictureMode.NEW, "Uma janela")
    designer = AsyncMock(read=AsyncMock(return_value=reading))
    await _run(designer, log).run()
    designer.draw.assert_not_awaited()


# Scenario: A new version of the files
def test_a_version_holds_only_the_pictures_its_slides_show(tmp_path: Path) -> None:
    used, left = f"{'a' * 32}.jpg", f"{'b' * 32}.jpg"
    root = tmp_path / "root"
    for name in ("slide_1.jpg", f"chosen/{used}", f"chosen/{left}", "earlier/x.jpg"):
        file = root / "images" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"x")
    slide = CarouselSlide(
        project_id=uuid4(), slide_number=1, slide_type="content", heading="", body=""
    )
    slide.extras = {"look": {"backdrop": {"picture": used}}}

    populate_staging(root, tmp_path / "staged", [slide])

    kept = {
        str(file.relative_to(tmp_path / "staged" / "images"))
        for file in (tmp_path / "staged").rglob("*.jpg")
    }
    assert kept == {"slide_1.jpg", f"chosen/{used}"}
    assert (root / "images" / "chosen" / left).is_file()
