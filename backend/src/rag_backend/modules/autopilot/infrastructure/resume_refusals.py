"""The status the autopilot and Telegram give each refusal of an approve or revise."""

from __future__ import annotations

from rag_backend.domain.constants.carousel_rubric import ERR_RUBRIC_SCORE_TOO_LOW
from rag_backend.domain.constants.carousel_workflow import (
    ERR_NOTHING_TO_REDRIVE,
    ERR_PRESENTATION_VALIDATION_BLOCKED,
    ERR_RESUME_ALREADY_IN_PROGRESS,
    ERR_RESUME_CAROUSEL_REJECTED,
    ERR_RESUME_RENDER_PENDING,
    ERR_REVISION_CAP_EXCEEDED,
)
from rag_backend.domain.constants.optimistic_locking import ERR_VERSION_CONFLICT
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from rag_backend.modules.business_profile import MissingAvatarError
from rag_backend.modules.editorial.public import (
    AutomationRun,
    ensure_final_approvable,
    is_provider_outage,
)


def resume_status(exc: BaseException) -> ResumeStatus | None:
    """The status of a refusal, or None for an error nobody expected."""
    if is_provider_outage(exc):
        return ResumeStatus.PROVIDER_OUTAGE
    if isinstance(exc, MissingAvatarError):
        return ResumeStatus.AVATAR_MISSING
    if not isinstance(exc, ValueError):
        return None
    return _REFUSALS.get(str(exc))


_REFUSALS: dict[str, ResumeStatus] = {
    ERR_VERSION_CONFLICT: ResumeStatus.VERSION_CONFLICT,
    ERR_REVISION_CAP_EXCEEDED: ResumeStatus.REVISION_CAP,
    ERR_RESUME_ALREADY_IN_PROGRESS: ResumeStatus.IN_PROGRESS,
    ERR_RESUME_RENDER_PENDING: ResumeStatus.RENDER_PENDING,
    ERR_NOTHING_TO_REDRIVE: ResumeStatus.NOT_PARKED,
    ERR_RESUME_CAROUSEL_REJECTED: ResumeStatus.CAROUSEL_REJECTED,
    ERR_PRESENTATION_VALIDATION_BLOCKED: ResumeStatus.CLAIMS_BLOCKED,
    ERR_RUBRIC_SCORE_TOO_LOW: ResumeStatus.REVIEW_HELD,
}


async def final_approve_refusal(run: AutomationRun) -> ResumeStatus | None:
    """What an approval of the final review would be refused for now, or None."""
    try:
        await ensure_final_approvable(run)
    except (MissingAvatarError, ValueError) as exc:
        status = resume_status(exc)
        if status is None:
            raise
        return status
    return None


__all__ = ["final_approve_refusal", "resume_status"]
