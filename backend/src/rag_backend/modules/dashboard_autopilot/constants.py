"""Names shared by the dashboard autopilot module."""

from __future__ import annotations

from enum import StrEnum

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
)

APPROVABLE_PHASES = frozenset({
    PHASE_RESEARCH,
    PHASE_OUTLINE,
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
})
"""The only steps the autopilot may approve. The final review is a person's."""


class Drive(StrEnum):
    """Who asked for the approvals: the autopilot, or the slides step."""

    AUTOPILOT = "autopilot"
    PICTURES = "pictures"


DRIVEN_PHASES = {
    Drive.AUTOPILOT: APPROVABLE_PHASES,
    Drive.PICTURES: frozenset({PHASE_CONTENT, PHASE_DESIGN}),
}
"""The steps each drive approves. The slides step approves the two before pictures."""


class StopReason(StrEnum):
    """Why the autopilot stopped before the final review."""

    RESEARCH = "research"
    OFF_TOPIC = "off_topic"
    UNREAD_LINK = "unread_link"
    OUTLINE = "outline"
    VOICE_SCORE = "voice_score"
    VOICE_NOT_SCORED = "voice_not_scored"
    BLOCKED_PHRASE = "blocked_phrase"
    QUALITY = "quality"
    DESIGN = "design"
    IMAGES = "images"
    STEP_FAILED = "step_failed"
    CAME_BACK = "came_back"
    OTHER_REVIEWER = "other_reviewer"
    REJECTED = "rejected"
    UNAPPLIED_EDIT = "unapplied_edit"
    CHECK_FAILED = "check_failed"


class AutopilotState(StrEnum):
    """What the switch of a carousel shows."""

    OFF = "off"
    ON = "on"
    STOPPED = "stopped"
    FINAL_REVIEW = "final_review"
    FINISHED = "finished"
    OWNER = "owner"


class PictureStart(StrEnum):
    """How the pictures of written slides come to be made."""

    BY_ITSELF = "by_itself"
    HELD = "held"
    ASKED = "asked"


DETAIL_MAX_CHARS = 200
SCAN_INTERVAL_SECONDS = 10.0

DASHBOARD_AUTOPILOT_TAG = "dashboard-autopilot"
PATH_CAROUSEL_AUTOPILOT = "/carousels/{project_id}/autopilot"
PATH_STUDIO_DEFAULT = "/studio-team/autopilot/default"

ERR_OWNER_AUTOPILOT = "carousel_driven_by_owner_autopilot"
ERR_NOT_APPROVABLE = "autopilot_may_not_approve:{phase}"

LOG_APPROVED = "dashboard_autopilot_approved"
LOG_STOPPED = "dashboard_autopilot_stopped"
LOG_STEP_FAILED = "dashboard_autopilot_step_failed"

__all__ = [
    "APPROVABLE_PHASES",
    "DASHBOARD_AUTOPILOT_TAG",
    "DETAIL_MAX_CHARS",
    "DRIVEN_PHASES",
    "ERR_NOT_APPROVABLE",
    "ERR_OWNER_AUTOPILOT",
    "LOG_APPROVED",
    "LOG_STEP_FAILED",
    "LOG_STOPPED",
    "PATH_CAROUSEL_AUTOPILOT",
    "PATH_STUDIO_DEFAULT",
    "SCAN_INTERVAL_SECONDS",
    "AutopilotState",
    "Drive",
    "PictureStart",
    "StopReason",
]
