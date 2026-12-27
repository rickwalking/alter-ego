"""The switch of one carousel, why it stopped, and what the screen shows."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_APPROVED_HOLD,
    PHASE_FINAL_REVIEW,
    PHASE_PUBLISHED,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    PHASE_STATUS_REJECTED,
)
from rag_backend.modules.dashboard_autopilot.constants import (
    APPROVABLE_PHASES,
    ERR_NOT_APPROVABLE,
    ERR_OWNER_AUTOPILOT,
    AutopilotState,
    PictureStart,
    StopReason,
)

_FINISHED_PHASES = frozenset({PHASE_APPROVED_HOLD, PHASE_PUBLISHED})


class ApprovalNotAllowedError(RuntimeError):
    """The autopilot tried to approve a step that belongs to a person."""

    def __init__(self, phase: str) -> None:
        super().__init__(ERR_NOT_APPROVABLE.format(phase=phase))


class OwnerAutopilotError(RuntimeError):
    """The carousel belongs to the owner's own autopilot."""

    def __init__(self) -> None:
        super().__init__(ERR_OWNER_AUTOPILOT)


@dataclass(frozen=True)
class StepMark:
    """One step of a carousel at one version of it.

    Every action of a person raises the version, so an unchanged mark means that
    nobody did anything since.
    """

    phase: str
    lock_version: int


@dataclass(frozen=True, kw_only=True)
class Stop:
    """Why the autopilot stopped, and at which step."""

    reason: StopReason
    at: StepMark
    detail: str = ""


@dataclass(frozen=True)
class Turn:
    """Someone turns a switch on or off."""

    is_on: bool
    user_id: str


@dataclass(frozen=True, kw_only=True)
class Switch:
    """The stored switch of a carousel. ``approved`` is the last step it approved."""

    is_on: bool = False
    set_by: str | None = None
    stop: Stop | None = None
    approved: StepMark | None = None


@dataclass(frozen=True, kw_only=True)
class CarouselStep:
    """Where the carousel is now."""

    mark: StepMark
    status: str
    assigned_reviewer: str | None = None
    is_archived: bool = False

    @property
    def waits(self) -> bool:
        """It waits for an approval the autopilot may give."""
        return (
            not self.is_archived
            and self.status == PHASE_STATUS_AWAITING_HUMAN
            and self.mark.phase in APPROVABLE_PHASES
        )


@dataclass(frozen=True, kw_only=True)
class AutopilotView:
    """What the switch of a carousel shows, and the step that was read for it."""

    state: AutopilotState
    phase: str = ""
    status: str = ""
    reason: StopReason | None = None
    detail: str = ""


@dataclass(frozen=True, kw_only=True)
class PictureStartView:
    """How the pictures start, and what holds them."""

    start: PictureStart
    reason: StopReason | None = None
    detail: str = ""


def ensure_approvable(phase: str) -> None:
    """Refuse every step that is not one of those before the final review."""
    if phase not in APPROVABLE_PHASES:
        raise ApprovalNotAllowedError(phase)


def is_due(switch: Switch, step: CarouselStep) -> bool:
    """The step waits, and the autopilot did not stop at this very one already.

    An edit that was not applied is looked at again: dropping it changes no version.
    """
    if not (switch.is_on and step.waits):
        return False
    return not _stopped_at(switch, step) or _stopped_for_an_edit(switch)


def person_needed(switch: Switch, step: CarouselStep) -> StopReason | None:
    """Why this step needs a person before any check is read."""
    if step.assigned_reviewer and step.assigned_reviewer != switch.set_by:
        return StopReason.OTHER_REVIEWER
    if switch.approved == step.mark:
        return StopReason.CAME_BACK
    return None


def view_of(switch: Switch, step: CarouselStep) -> AutopilotView:
    """The state of the switch, with the reason when it stopped."""
    if _finished(step):
        return AutopilotView(state=AutopilotState.FINISHED)
    if not switch.is_on:
        return AutopilotView(state=AutopilotState.OFF)
    if step.status in _BROKEN:
        return AutopilotView(state=AutopilotState.STOPPED, reason=_BROKEN[step.status])
    if step.status == PHASE_STATUS_AWAITING_HUMAN:
        return _waiting_view(switch, step)
    return AutopilotView(state=AutopilotState.ON)


def picture_start_of(switch: Switch, step: CarouselStep) -> PictureStartView:
    """A carousel nobody marked waits for a person to ask for its pictures."""
    if not switch.is_on:
        return PictureStartView(start=PictureStart.ASKED)
    if switch.stop is None or not _stopped_at(switch, step):
        return PictureStartView(start=PictureStart.BY_ITSELF)
    return PictureStartView(
        start=PictureStart.HELD,
        reason=switch.stop.reason,
        detail=switch.stop.detail,
    )


def _waiting_view(switch: Switch, step: CarouselStep) -> AutopilotView:
    if step.mark.phase == PHASE_FINAL_REVIEW:
        return AutopilotView(state=AutopilotState.FINAL_REVIEW)
    if switch.stop is None or not _stopped_at(switch, step):
        return AutopilotView(state=AutopilotState.ON)
    return AutopilotView(
        state=AutopilotState.STOPPED,
        reason=switch.stop.reason,
        detail=switch.stop.detail,
    )


def _stopped_at(switch: Switch, step: CarouselStep) -> bool:
    """It stopped at this very step and nobody did anything since."""
    return switch.stop is not None and switch.stop.at == step.mark


def _stopped_for_an_edit(switch: Switch) -> bool:
    return switch.stop is not None and switch.stop.reason is StopReason.UNAPPLIED_EDIT


_BROKEN = {
    PHASE_STATUS_FAILED: StopReason.STEP_FAILED,
    PHASE_STATUS_REJECTED: StopReason.REJECTED,
}


def _finished(step: CarouselStep) -> bool:
    if step.mark.phase in _FINISHED_PHASES:
        return True
    return (
        step.mark.phase == PHASE_FINAL_REVIEW and step.status == PHASE_STATUS_APPROVED
    )


__all__ = [
    "ApprovalNotAllowedError",
    "AutopilotView",
    "CarouselStep",
    "OwnerAutopilotError",
    "PictureStartView",
    "StepMark",
    "Stop",
    "Switch",
    "Turn",
    "ensure_approvable",
    "is_due",
    "person_needed",
    "picture_start_of",
    "view_of",
]
