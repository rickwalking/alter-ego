"""The time an automatic cover's scene may take.

Feature: Varied automatic covers
(tests/features/autopilot_varied_covers_ae0689.feature).
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from rag_backend.application.services.carousel.cover_prompt_ideas_service import (
    CoverIdeasPorts,
)
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_generation import COVER_GENERATION_GRACE_SECONDS
from rag_backend.domain.constants.cover_prompt_ideas import (
    IDEA_ATTEMPTS,
    IDEAS_TIMEOUT_SECONDS,
)
from rag_backend.domain.constants.cover_scene import SCENE_TIMEOUT_SECONDS
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.external import chat_model_factory
from rag_backend.modules.editorial.infrastructure import carousel_cover_scene


def test_each_scene_call_may_take_a_minute(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: The scene call asks for few ideas and waits longer."""
    seen: list[CoverIdeasPorts] = []
    monkeypatch.setattr(
        chat_model_factory, "build_chat_model", lambda *_args: MagicMock()
    )
    monkeypatch.setattr(carousel_cover_scene, "CoverPromptIdeasService", seen.append)
    now = datetime.now(UTC)
    project = CarouselProject(
        topic="Agentes de IA",
        audience="devs",
        niche="IA",
        created_at=now,
        updated_at=now,
    )

    carousel_cover_scene.scene_service(
        carousel_cover_scene.SceneBrief(
            project=project, topic=project.topic, rules=SceneRules()
        )
    )

    assert [ports.timeout_seconds for ports in seen] == [60.0]
    assert IDEA_ATTEMPTS == 2
    assert IDEAS_TIMEOUT_SECONDS == 12.0


def test_the_scene_fits_the_grace_of_a_pending_cover() -> None:
    """Scenario: A cover whose scene took two minutes is not given up.

    A generation that has not started is failed once it is older than the bridge
    time plus this grace.
    """
    assert IDEA_ATTEMPTS * SCENE_TIMEOUT_SECONDS <= COVER_GENERATION_GRACE_SECONDS
