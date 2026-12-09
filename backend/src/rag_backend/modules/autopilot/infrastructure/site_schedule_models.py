"""ORM row for a site schedule: a carousel without an autopilot run, due at a time."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.modules.autopilot.constants import (
    CAROUSEL_PROJECT_FK,
    CAROUSEL_PROJECT_ID_LENGTH,
)
from rag_backend.modules.autopilot.infrastructure.models import AutopilotOrmBase
from rag_backend.modules.autopilot.recovery_constants import ON_DELETE_CASCADE
from rag_backend.modules.autopilot.site_schedule_constants import (
    FK_SITE_SCHEDULE_PROJECT,
    INDEX_SITE_SCHEDULES_AT,
    TABLE_SITE_PUBLISH_SCHEDULES,
)


class SitePublishScheduleModel(AutopilotOrmBase):
    """One row per scheduled carousel; the primary key makes the time unique."""

    __tablename__ = TABLE_SITE_PUBLISH_SCHEDULES
    __table_args__ = (Index(INDEX_SITE_SCHEDULES_AT, "scheduled_at"),)

    carousel_project_id: Mapped[str] = mapped_column(
        String(CAROUSEL_PROJECT_ID_LENGTH),
        ForeignKey(
            CAROUSEL_PROJECT_FK,
            name=FK_SITE_SCHEDULE_PROJECT,
            ondelete=ON_DELETE_CASCADE,
        ),
        primary_key=True,
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
