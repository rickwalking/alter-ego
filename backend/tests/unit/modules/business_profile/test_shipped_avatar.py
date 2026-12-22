"""The photo the personal profile names is a file of the repository.

Gherkin: tests/features/profile_slide_identity.feature
"""

from __future__ import annotations

from rag_backend.application.services.carousel.final_review_avatar import has_avatar
from rag_backend.domain.models import CarouselProject


# Scenario: Personal CTA is unchanged
def test_a_personal_carousel_has_the_shipped_photo() -> None:
    assert has_avatar(CarouselProject(topic="t", audience="a", niche="n"))
