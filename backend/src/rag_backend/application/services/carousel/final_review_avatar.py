"""A carousel cannot pass final review without the avatar its last slide needs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_export_assets import (
    avatar_source,
)
from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel_template.identity import (
    project_avatar_src,
)
from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    REVIEW_ACTION_APPROVE,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import MissingAvatarError, carousel_profile


@dataclass(frozen=True)
class ReviewDecision:
    """The review action a carousel is about to take, and the phase it is in.

    ``edited`` are the slides sent along with the decision, and ``reason`` is why a
    person approves below the minimum.
    """

    project_id: str
    action: str
    phase: str
    edited: list[dict[str, object]] = field(default_factory=list)
    reason: str = ""

    @property
    def is_final_approve(self) -> bool:
        """True when this approves the finished carousel."""
        return self.action == REVIEW_ACTION_APPROVE and self.phase == PHASE_FINAL_REVIEW


async def ensure_final_review_avatar(
    db: AsyncSession | None, decision: ReviewDecision
) -> None:
    """Raise ``MissingAvatarError`` when a final approve lacks a required avatar."""
    if db is None or not decision.is_final_approve:
        return
    project = await load_carousel_project(db, decision.project_id)
    if project is None or not project_policy(project).cta_avatar_required:
        return
    if not has_avatar(project):
        raise MissingAvatarError


async def ensure_avatar_to_publish(db: AsyncSession, project_id: str) -> None:
    """The final-approve check, for a publish that approves the review itself."""
    await ensure_final_review_avatar(
        db, ReviewDecision(project_id, REVIEW_ACTION_APPROVE, PHASE_FINAL_REVIEW)
    )


def has_avatar(project: CarouselProject) -> bool:
    """The project's own avatar, or a profile avatar whose file exists.

    A persona without a photo signs without one: the editor says so, and it is not held.
    """
    if project.author_identity is not None:
        return True
    if project_avatar_src(project) is not None:
        return True
    asset = carousel_profile(project).identity.avatar_asset
    if asset is None:
        return False
    staged = Path(project.output_dir or "") / SHARED_IMAGES_DIR_NAME / asset
    return staged.is_file() or avatar_source(asset) is not None


__all__ = [
    "ReviewDecision",
    "ensure_avatar_to_publish",
    "ensure_final_review_avatar",
    "has_avatar",
]
