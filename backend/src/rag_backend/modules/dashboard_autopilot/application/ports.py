"""What the dashboard autopilot reads and changes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from rag_backend.modules.dashboard_autopilot.constants import StopReason
from rag_backend.modules.dashboard_autopilot.domain.models import (
    CarouselStep,
    StepMark,
    Stop,
    Switch,
    Turn,
)


class Verdict(StrEnum):
    """What the checks say about the step a carousel waits at."""

    PASSED = "passed"
    HELD = "held"
    WAITING = "waiting"


@dataclass(frozen=True, kw_only=True)
class Checked:
    """The verdict on one step."""

    verdict: Verdict
    mark: StepMark
    reason: StopReason = StopReason.CHECK_FAILED
    detail: str = ""


class SwitchRows(Protocol):
    """The switches of the carousels. The caller commits."""

    async def read(self, project_id: str) -> Switch:
        """The switch; off when nobody ever touched it."""
        ...

    async def hold(self, project_id: str) -> Switch:
        """The switch, locked until the caller's transaction ends."""
        ...

    async def turn(self, project_id: str, turn: Turn) -> None:
        """Set the switch and forget why it stopped and what it approved."""
        ...

    async def stopped(self, project_id: str, stop: Stop) -> None:
        """Keep why the autopilot stopped."""
        ...

    async def approved(self, project_id: str, mark: StepMark) -> None:
        """Keep the last step it approved and forget the stop before it."""
        ...


class StudioDefaults(Protocol):
    """Whether new carousels of a studio start with the autopilot on."""

    async def is_on(self, company_key: str) -> bool:
        """Off until someone turns it on."""
        ...

    async def turn(self, company_key: str, turn: Turn) -> None:
        """Set the default."""
        ...


class Carousels(Protocol):
    """What the autopilot sees of a carousel."""

    async def step(self, project_id: str) -> CarouselStep | None:
        """Where it is now, or None when it is gone."""
        ...

    async def is_owners(self, project_id: str) -> bool:
        """The owner's own autopilot made or drives it."""
        ...

    async def is_busy(self, project_id: str) -> bool:
        """A queued step or a change of its slides is under way."""
        ...


class Desk(Protocol):
    """One unit of work of the autopilot."""

    @property
    def switches(self) -> SwitchRows:
        """The switches, in this unit of work."""
        ...

    @property
    def carousels(self) -> Carousels:
        """The carousels, in this unit of work."""
        ...

    async def check(self, project_id: str) -> Checked:
        """Read the checks of the step it waits at."""
        ...

    async def has_unapplied_edit(self, project_id: str) -> bool:
        """Someone changed slides in the editor and did not apply them yet.

        No edit can be saved from here until this unit of work ends.
        """
        ...

    async def approve(self, project_id: str, mark: StepMark) -> int | None:
        """Approve like a person would; the new version, or None when refused."""
        ...

    async def commit(self) -> None:
        """Keep everything of this unit of work."""
        ...

    async def announce(self, project_id: str, phase: str) -> None:
        """Tell the open pages that a step started; after the commit."""
        ...


class Desks(Protocol):
    """Opens one unit of work per carousel."""

    def waiting(self) -> AsyncIterator[str]:
        """The carousels with the switch on that wait at a step."""
        ...

    def open(self, project_id: str) -> AbstractAsyncContextManager[Desk | None]:
        """A unit of work, or None while something else drives the carousel."""
        ...


__all__ = [
    "Carousels",
    "Checked",
    "Desk",
    "Desks",
    "StudioDefaults",
    "SwitchRows",
    "Verdict",
]
