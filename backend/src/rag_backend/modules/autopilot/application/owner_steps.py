"""Compare-and-set steps the owner webhook is allowed to request.

``APPROVE_REFUSED_STEP``: the editorial approve refused the owner's Approve, so
the review stays open. ``COVER_STEP``: "Usar capa do Grok" on the review queues
a slide-1 re-render. ``AUTOFIX_STEP``: "Fix issues" queues a deterministic
repair for the worker tick. ``EXPIRED_PUBLISH_STEP``: the review window ended on a
carousel the owner had approved in the studio, who publishes it later.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from rag_backend.modules.autopilot.cover_constants import REASON_COVER_SWITCH
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.recovery_constants import REASON_APPROVE_REFUSED
from rag_backend.modules.autopilot.webhook_constants import (
    REASON_APPROVE_FAILED,
    REASON_OWNER_APPROVED,
    REASON_OWNER_AUTOFIX,
    REASON_OWNER_REJECTED,
    REASON_OWNER_RETRY,
    REASON_OWNER_REWORK,
)

_AWAITING = AutopilotRunState.AWAITING_OWNER
_PUBLISHING = AutopilotRunState.PUBLISHING
_REJECTED = AutopilotRunState.REJECTED
_REWORKING = AutopilotRunState.REWORKING
_PUBLISH_FAILED = AutopilotRunState.PUBLISH_FAILED
_EXPIRED = AutopilotRunState.EXPIRED


@dataclass(frozen=True, kw_only=True)
class OwnerStep:
    """One compare-and-set this use case is allowed to request."""

    expected: AutopilotRunState
    new: AutopilotRunState
    reason: str

    def command(self, run_id: UUID) -> TransitionCommand:
        """This step for one run."""
        return TransitionCommand(
            run_id=run_id, expected=self.expected, new=self.new, reason=self.reason
        )


APPROVE_STEP = OwnerStep(
    expected=_AWAITING,
    new=_PUBLISHING,
    reason=REASON_OWNER_APPROVED,
)
APPROVE_FAILED_STEP = OwnerStep(
    expected=_PUBLISHING,
    new=_PUBLISH_FAILED,
    reason=REASON_APPROVE_FAILED,
)
REJECT_STEP = OwnerStep(
    expected=_AWAITING,
    new=_REJECTED,
    reason=REASON_OWNER_REJECTED,
)
RETRY_STEP = OwnerStep(
    expected=_PUBLISH_FAILED,
    new=_PUBLISHING,
    reason=REASON_OWNER_RETRY,
)
EXPIRED_PUBLISH_STEP = OwnerStep(
    expected=_EXPIRED,
    new=_PUBLISHING,
    reason=REASON_OWNER_APPROVED,
)
REWORK_STEP = OwnerStep(
    expected=_AWAITING,
    new=_REWORKING,
    reason=REASON_OWNER_REWORK,
)
APPROVE_REFUSED_STEP = OwnerStep(
    expected=_PUBLISHING,
    new=_AWAITING,
    reason=REASON_APPROVE_REFUSED,
)
COVER_STEP = OwnerStep(
    expected=_AWAITING,
    new=_REWORKING,
    reason=REASON_COVER_SWITCH,
)
AUTOFIX_STEP = OwnerStep(
    expected=_AWAITING,
    new=_REWORKING,
    reason=REASON_OWNER_AUTOFIX,
)
