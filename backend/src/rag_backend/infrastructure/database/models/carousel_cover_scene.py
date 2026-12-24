"""SQLAlchemy model of the written scene of an automatic slide-1 cover.

One row per automatic generation whose direction was written (none when the
title was used). The next covers read the latest ones to stay away from their
clothes, poses and places. Deleting the generation removes it.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from rag_backend.domain.constants.cover_generation import TABLE_COVER_GENERATIONS
from rag_backend.domain.constants.cover_scene import (
    SCENE_FIELD_MAX_LEN,
    TABLE_COVER_SCENES,
)
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36


class CarouselCoverSceneModel(Base):
    """The scene sent with one automatic generation."""

    __tablename__ = TABLE_COVER_SCENES

    generation_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey(f"{TABLE_COVER_GENERATIONS}.id", ondelete="CASCADE"),
        primary_key=True,
    )
    location: Mapped[str] = mapped_column(String(SCENE_FIELD_MAX_LEN), nullable=False)
    wardrobe: Mapped[str] = mapped_column(String(SCENE_FIELD_MAX_LEN), nullable=False)
    pose: Mapped[str] = mapped_column(String(SCENE_FIELD_MAX_LEN), nullable=False)
    angle: Mapped[str] = mapped_column(String(SCENE_FIELD_MAX_LEN), nullable=False)
    light: Mapped[str] = mapped_column(String(SCENE_FIELD_MAX_LEN), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def to_entity(self) -> CoverScene:
        """The domain scene."""
        return CoverScene(
            location=self.location,
            wardrobe=self.wardrobe,
            pose=self.pose,
            angle=self.angle,
            light=self.light,
            prompt=self.prompt,
        )

    @classmethod
    def from_entity(
        cls, generation_id: str, scene: CoverScene
    ) -> CarouselCoverSceneModel:
        """A new row for the generation's ``scene``."""
        return cls(
            generation_id=generation_id,
            location=scene.location,
            wardrobe=scene.wardrobe,
            pose=scene.pose,
            angle=scene.angle,
            light=scene.light,
            prompt=scene.prompt,
        )
