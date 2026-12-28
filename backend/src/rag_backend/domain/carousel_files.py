"""Whether a carousel at its last step has the files of its present slides."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Protocol

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_PUBLISHED,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
)
from rag_backend.domain.models.carousel import CarouselStatus

MAKING_TAKES_AT_MOST = timedelta(minutes=10)
"""After this long without an end, whoever made the files is gone."""

_LAST_STEPS = frozenset({PHASE_FINAL_REVIEW, PHASE_PUBLISHED})
_AT_REST = frozenset({
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_FAILED,
})
"""A step that failed at the end failed while it made the files."""


class CarouselFiles(StrEnum):
    """``OWED``: there are files, of slides that changed since."""

    READY = "ready"
    MAKING = "making"
    MISSING = "missing"
    OWED = "owed"


def carousel_files(status: str, owed_since: datetime | None) -> CarouselFiles:
    """What the files are at, from the row's status and its owed-files marker."""
    if status == CarouselStatus.COMPLETED:
        return CarouselFiles.READY if owed_since is None else CarouselFiles.OWED
    if status == CarouselStatus.FAILED or owed_since is None:
        return CarouselFiles.MISSING
    since = owed_since if owed_since.tzinfo else owed_since.replace(tzinfo=UTC)
    fresh = datetime.now(UTC) - since < MAKING_TAKES_AT_MOST
    return CarouselFiles.MAKING if fresh else CarouselFiles.MISSING


def waits_at_last_step(phase: str | None, phase_status: str | None) -> bool:
    """Whether the carousel should have its files: nothing runs that will make them."""
    return phase in _LAST_STEPS and phase_status in _AT_REST


class FilesRow(Protocol):
    """The part of a carousel that tells about its files."""

    @property
    def status(self) -> str: ...

    @property
    def needs_republish_since(self) -> datetime | None: ...

    @property
    def current_phase(self) -> str | None: ...

    @property
    def phase_status(self) -> str | None: ...


def misses_files(row: FilesRow) -> bool:
    """Whether it waits at its last step without the files it should have."""
    files = carousel_files(row.status, row.needs_republish_since)
    at_rest = waits_at_last_step(row.current_phase, row.phase_status)
    return at_rest and files is CarouselFiles.MISSING


__all__ = [
    "MAKING_TAKES_AT_MOST",
    "CarouselFiles",
    "FilesRow",
    "carousel_files",
    "misses_files",
    "waits_at_last_step",
]
