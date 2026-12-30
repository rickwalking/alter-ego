"""Business profile and author columns of ``carousel_projects`` (ADR-0032).

All are nullable: NULL is a carousel from before profiles existed, which is a
personal one, or one that signs as its studio.
``visual_template`` NULL is a carousel drawn with its studio's template (ADR-0040). They are written on create only, never on update.
"""

from __future__ import annotations

from typing import TypedDict

from pydantic import JsonValue
from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.domain.constants.visual_templates import VISUAL_TEMPLATE_CHARS
from rag_backend.domain.models import CarouselProject

BUSINESS_PROFILE_KEY_CHARS = 40


class BusinessProfileFields(TypedDict):
    """The entity keyword arguments these columns hydrate."""

    business_profile_key: str | None
    business_profile_snapshot: dict[str, JsonValue] | None
    author_identity: dict[str, JsonValue] | None
    visual_template: str | None


class CarouselBusinessProfileColumns:
    """Columns mixed into ``CarouselProjectModel``."""

    business_profile_key: Mapped[str | None] = mapped_column(
        String(BUSINESS_PROFILE_KEY_CHARS), nullable=True
    )
    business_profile_snapshot: Mapped[dict[str, JsonValue] | None] = mapped_column(
        JSON(none_as_null=True), nullable=True
    )
    author_identity: Mapped[dict[str, JsonValue] | None] = mapped_column(
        JSON(none_as_null=True), nullable=True
    )
    visual_template: Mapped[str | None] = mapped_column(
        String(VISUAL_TEMPLATE_CHARS), nullable=True
    )

    def business_profile_fields(self) -> BusinessProfileFields:
        """The entity keyword arguments for these columns."""
        return BusinessProfileFields(
            business_profile_key=self.business_profile_key,
            business_profile_snapshot=self.business_profile_snapshot,
            author_identity=self.author_identity,
            visual_template=self.visual_template,
        )

    def write_business_profile(self, entity: CarouselProject) -> None:
        """Copy the stamped profile from a new entity (create)."""
        self.business_profile_key = entity.business_profile_key
        self.business_profile_snapshot = entity.business_profile_snapshot
        self.author_identity = entity.author_identity
        self.visual_template = entity.visual_template


__all__ = ["CarouselBusinessProfileColumns"]
