"""The Telegram card for a schedule set or cancelled on the publish page. Pure.

A site schedule says when, with the scheduled buttons (publish now, change, cancel);
a site cancel reopens the review buttons. The "when" label is the transition detail.
"""

from __future__ import annotations

from uuid import UUID

from rag_backend.modules.autopilot.domain.messages import (
    InlineKeyboard,
    StatusCopy,
    review_keyboard,
)
from rag_backend.modules.autopilot.domain.schedule_keyboards import (
    scheduled_keyboard,
)
from rag_backend.modules.autopilot.site_schedule_constants import (
    KIND_SITE_SCHEDULED,
    KIND_SITE_UNSCHEDULED,
    TEXT_SITE_SCHEDULED,
    TEXT_SITE_UNSCHEDULED,
)


def site_status_text(kind: str, copy: StatusCopy) -> str | None:
    """The card text for a site schedule notice, or None for any other kind."""
    if kind == KIND_SITE_SCHEDULED:
        return TEXT_SITE_SCHEDULED.format(when=copy.detail)
    if kind == KIND_SITE_UNSCHEDULED:
        return TEXT_SITE_UNSCHEDULED
    return None


def site_status_keyboard(kind: str, run_id: UUID) -> InlineKeyboard | None:
    """The buttons of a site schedule notice, or None for any other kind."""
    if kind == KIND_SITE_SCHEDULED:
        return scheduled_keyboard(run_id)
    if kind == KIND_SITE_UNSCHEDULED:
        return review_keyboard(run_id)
    return None


__all__ = ["site_status_keyboard", "site_status_text"]
