"""ORM row for ``autopilot_found_covers`` (ADR-0043).

One row for a topic that asked for a found cover, or whose run searched one. A table of
its own: production creates a missing table at startup but adds no column to an old one.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.modules.autopilot.constants import TOPIC_CANDIDATE_FK
from rag_backend.modules.autopilot.found_cover_constants import (
    COVER_CHOICE_MAX_CHARS,
    FK_FOUND_COVER_TOPIC,
    TABLE_FOUND_COVERS,
)
from rag_backend.modules.autopilot.infrastructure.models import AutopilotOrmBase
from rag_backend.modules.autopilot.recovery_constants import ON_DELETE_CASCADE

_DOCUMENT = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")


class AutopilotFoundCoverModel(AutopilotOrmBase):
    """The wish of a topic, the photos that fit it and what slide 1 shows."""

    __tablename__ = TABLE_FOUND_COVERS

    topic_candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            TOPIC_CANDIDATE_FK, name=FK_FOUND_COVER_TOPIC, ondelete=ON_DELETE_CASCADE
        ),
        primary_key=True,
    )
    keywords: Mapped[list[dict[str, str]]] = mapped_column(_DOCUMENT, nullable=False)
    searched: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    photos: Mapped[list[dict[str, str]]] = mapped_column(_DOCUMENT, nullable=False)
    shown: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    switches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    choice: Mapped[str | None] = mapped_column(
        String(COVER_CHOICE_MAX_CHARS), nullable=True
    )
    photo: Mapped[dict[str, str] | None] = mapped_column(_DOCUMENT, nullable=True)
    designed: Mapped[dict[str, str] | None] = mapped_column(_DOCUMENT, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


__all__ = ["AutopilotFoundCoverModel"]
