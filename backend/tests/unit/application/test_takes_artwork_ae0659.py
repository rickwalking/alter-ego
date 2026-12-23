"""The editor knows when no slide will ever store a generated image.

Gherkin: tests/features/beta_rehearsal_ae0659.feature
"""

from __future__ import annotations

import pytest

from rag_backend.api.routes.carousels.editorial_workflow_routes_layouts import (
    apply_checklist_slides,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowStateResponse
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.domain.models import CarouselProject
from tests.support.insurance_deployment import insurance_project, serve_insurance

pytestmark = pytest.mark.unit


def _takes_artwork(project: CarouselProject) -> bool:
    response = EditorialWorkflowStateResponse(
        project_id=str(project.id), current_phase="images", phase_status="pending"
    )
    return apply_checklist_slides(response, project).takes_artwork


# Scenario: The template draws its own pictures
def test_an_insurance_carousel_takes_no_artwork(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    assert _takes_artwork(insurance_project()) is False


# Scenario: The slides take generated images
@pytest.mark.parametrize("mode", [None, "pov", "news_analysis"])
def test_a_personal_carousel_takes_artwork(mode: str | None) -> None:
    project = CarouselProject(topic="t", audience="a", niche="n", content_mode=mode)
    if mode is not None:
        project.presentation_policy_version = create_time_policy_version(mode)
    assert _takes_artwork(project) is True
