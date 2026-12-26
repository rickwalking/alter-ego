"""A company's final approval is about the words its slides draw.

Gherkin: tests/features/review_what_is_drawn_ae0727.feature
"""

from __future__ import annotations

import pytest
from sqlalchemy import update

from rag_backend.application.services.carousel import final_review_scores
from rag_backend.application.services.carousel.final_review_scores import (
    changes_scored_text,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_NEON_SHELL
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CarouselSlideModel
from rag_backend.modules.business_profile import BusinessProfile, carousel_profile
from tests.integration.final_review_support import (
    APPROVED,
    CLEAR,
    UNCLEAR,
    ReviewWorld,
    final_status,
    review,
    slide_saying,
)
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

__all__ = ["review"]


async def _strip(review: ReviewWorld, text: str) -> None:
    """Save an opening strip, which no slide with a text draws."""
    async with get_session_maker()() as session:
        await session.execute(
            update(CarouselSlideModel)
            .where(CarouselSlideModel.project_id == review.project_id)
            .values(extras={"tldr_strip": text})
        )
        await session.commit()


# Scenario: A saved text that is not drawn is left out
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_the_reviewer_gets_what_is_drawn(
    review: ReviewWorld, company: str
) -> None:
    await review.open(company, CLEAR)
    await _strip(review, UNCLEAR)
    await review.to_final_review()
    [request] = review.judge.read
    assert request.content == f"Slide 2: Quem recebe\n{CLEAR}"


# Scenario: A template that does not tell what it draws keeps every saved text
async def test_another_template_keeps_every_text(
    review: ReviewWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    def neon(project: CarouselProject) -> BusinessProfile:
        profile = carousel_profile(project)
        visual = profile.visual.model_copy(update={"template": TEMPLATE_NEON_SHELL})
        return profile.model_copy(update={"visual": visual})

    monkeypatch.setattr(final_review_scores, "carousel_profile", neon)
    await review.open(TEST_COMPANY, CLEAR)
    await _strip(review, UNCLEAR)
    await review.to_final_review()
    [request] = review.judge.read
    assert request.content == f"Slide 2: Quem recebe\n{CLEAR}\n{UNCLEAR}"


# Scenario: A change to a text no reader sees asks for no new scores
async def test_a_hidden_change_keeps_the_scores(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY, CLEAR)
    await review.to_final_review()
    await _strip(review, UNCLEAR)
    assert final_status(await review.approve()) == APPROVED
    assert len(review.judge.read) == 1

    before = slide_saying(CLEAR)
    copy = slide_saying(CLEAR)["presentation_pt"]
    assert isinstance(copy, dict)
    hidden = {**before, "presentation_pt": {**copy, "tldr_strip": UNCLEAR}}
    async with get_session_maker()() as session:
        for after, changed in ((hidden, False), (slide_saying(UNCLEAR), True)):
            texts = ([before], [after])
            assert (
                await changes_scored_text(session, review.project_id, texts) is changed
            )
