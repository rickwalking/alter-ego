"""The last look at a carousel whose claims are checked, right before it goes out.

Two things have to hold: the rules for claims, which are code, find nothing in the texts
as they are saved now, and the insurer approved exactly this content. A check that
cannot be done refuses the carousel, as a broken rule does.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.claims_gate import (
    post_violations,
    slide_violations,
)
from rag_backend.application.services.carousel.claims_policy import claim_rules_of
from rag_backend.application.services.carousel.picture_files import slide_picture
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CAPTION,
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_LINKEDIN_POST_EN,
    STATE_FIELD_LINKEDIN_POST_PT,
    STATE_FIELD_LOCALIZED_SLIDES,
)
from rag_backend.domain.models import CarouselProject, CarouselSlide
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import (
    ERR_CLAIMS_UNCHECKED,
    BusinessProfile,
    InsurerApprover,
    carousel_profile,
)
from rag_backend.modules.company_channels.constants import (
    ERR_APPROVAL_OUTDATED,
    ERR_INSURER_APPROVAL,
    ERR_PROOF_GONE,
    ERR_TEXTS_REFUSED,
    LOG_CHECK_FAILED,
    SLIDE_FILE,
)
from rag_backend.modules.company_channels.domain.errors import NotPublishableError
from rag_backend.modules.company_channels.infrastructure.approval_rows import (
    readable_proof,
    standing_approval,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import InsurerApprovalModel

WorkflowStates = Callable[[str], Awaitable[Mapping[str, object] | None]]
"""Reads what a carousel was made with, its sources among it; None when it is gone."""

logger = get_logger()
_BRIEF = "brief"


@dataclass(frozen=True)
class SavedCarousel:
    """A finished carousel as it is stored now, and the company as it is now."""

    project: CarouselProject
    slides: Sequence[CarouselSlide]
    company: BusinessProfile

    @property
    def records(self) -> list[dict[str, object]]:
        """The texts of the slides in both languages, with their sources and labels."""
        return localized_from_slides(list(self.slides))


@dataclass(frozen=True)
class Insured:
    """What the last look found; ``refusal`` is None when it may go out."""

    content_hash: str
    refused: tuple[SlideValidationViolation, ...]
    approval: InsurerApprovalModel | None
    approver: InsurerApprover
    has_proof: bool = False

    @property
    def refusal(self) -> str | None:
        """The first thing in the way."""
        if self.refused:
            return ERR_TEXTS_REFUSED
        if self.approval is None:
            return ERR_INSURER_APPROVAL
        if self.approval.content_hash != self.content_hash:
            return ERR_APPROVAL_OUTDATED
        if not self.has_proof:
            return ERR_PROOF_GONE
        return None


class InsuredRefusedError(NotPublishableError):
    """A text is refused or the insurer did not approve this content."""

    def __init__(self, code: str, insured: Insured) -> None:
        self.insured = insured
        super().__init__(code)


def _file_hash(saved: SavedCarousel, language: str, number: int) -> str:
    """The drawn slide itself, with its picture, its texts and its footer."""
    found = slide_picture(saved.project, language, SLIDE_FILE.format(number=number))
    return hashlib.sha256(found.read_bytes()).hexdigest() if found else ""


def content_hash(saved: SavedCarousel) -> str:
    """One number for all the insurer approves; it changes when any of it does.

    The slides as drawn and as written in both languages, the caption, the facts of the
    company that stand on them, and who approves for the insurer.
    """
    company, stored = saved.company, carousel_profile(saved.project)
    parts = [
        saved.records,
        [
            _file_hash(saved, language, slide.slide_number)
            for language in (LANGUAGE_PT, LANGUAGE_EN)
            for slide in saved.slides
        ],
        (saved.project.caption or "").strip(),
        company.identity.model_dump(mode="json"),
        company.gates.model_dump(mode="json"),
        stored.identity.model_dump(mode="json"),
        stored.gates.model_dump(mode="json"),
    ]
    text = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def _refused_texts(
    saved: SavedCarousel, made_with: Mapping[str, object] | None
) -> tuple[SlideValidationViolation, ...]:
    """What the rules refuse in the saved texts; raises when they cannot be read."""
    rules, records = claim_rules_of(saved.company), saved.records
    if made_with is None or not isinstance(made_with.get(_BRIEF), Mapping):
        raise LookupError
    if rules is None or not records:
        raise LookupError
    state = {
        **made_with,
        STATE_FIELD_CLAIM_RULES: rules,
        STATE_FIELD_LOCALIZED_SLIDES: records,
        STATE_FIELD_CAPTION: saved.project.caption,
        STATE_FIELD_LINKEDIN_POST_PT: saved.project.linkedin_post_pt,
        STATE_FIELD_LINKEDIN_POST_EN: saved.project.linkedin_post_en,
    }
    found = [*slide_violations(state, records), *post_violations(state)]
    return tuple(each for each in found if each.is_blocker)


@dataclass(frozen=True)
class LastLook:
    """Where the last look reads what it needs."""

    session: AsyncSession
    states: WorkflowStates | None

    async def at(self, saved: SavedCarousel) -> Insured:
        """What stands in the way of the carousel, if anything.

        Raises ``NotPublishableError`` when a check could not be done.
        """
        project_id = str(saved.project.id)
        try:
            made_with = None if self.states is None else await self.states(project_id)
            refused = await asyncio.to_thread(_refused_texts, saved, made_with)
            content = await asyncio.to_thread(content_hash, saved)
        except Exception as exc:
            logger.warning(
                LOG_CHECK_FAILED, project_id=project_id, error_type=type(exc).__name__
            )
            raise NotPublishableError(ERR_CLAIMS_UNCHECKED) from None
        approval = await standing_approval(self.session, saved.company.key, project_id)
        approver = saved.company.gates.approver or InsurerApprover()
        has_proof = (
            approval is not None
            and await readable_proof(self.session, approval) is not None
        )
        return Insured(content, refused, approval, approver, has_proof)

    async def ensure(self, saved: SavedCarousel) -> Insured:
        """The same, raising ``InsuredRefusedError`` unless the carousel may go out."""
        found = await self.at(saved)
        if found.refusal is not None:
            raise InsuredRefusedError(found.refusal, found)
        return found


__all__ = [
    "Insured",
    "InsuredRefusedError",
    "LastLook",
    "SavedCarousel",
    "WorkflowStates",
    "content_hash",
]
