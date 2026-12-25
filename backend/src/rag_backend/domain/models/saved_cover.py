"""A generated cover kept for later carousels, and the order it is offered in."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from rag_backend.domain.constants.slide_cover import COVER_KIND_AI_IMAGE
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.domain.models.slide_cover import SlideCover

_NEVER = datetime.min.replace(tzinfo=UTC)


@dataclass(frozen=True, kw_only=True)
class CoverShelf:
    """Whose covers may be read: one company's, and in the personal studio one
    owner's (``owner_id`` is None where the whole company shares them)."""

    company: str
    owner_id: str | None


@dataclass(frozen=True, kw_only=True)
class CoverUses:
    """How many carousels use a cover, and when the newest of them was created."""

    count: int = 0
    latest: datetime | None = None


@dataclass(frozen=True, kw_only=True)
class SavedCover:
    """One cover of a library with its uses and its stored picture."""

    asset: CarouselCreatorAsset
    uses: CoverUses
    path: Path

    @property
    def asset_id(self) -> UUID:
        """The creator asset's id."""
        return self.asset.id


def least_used(covers: Iterable[SavedCover]) -> tuple[SavedCover, ...]:
    """Least used first; then the one not used for longest; then the newest."""
    newest_first = sorted(
        covers,
        key=lambda c: (_aware(c.asset.created_at), str(c.asset_id)),
        reverse=True,
    )
    return tuple(
        sorted(newest_first, key=lambda c: (c.uses.count, _aware(c.uses.latest)))
    )


def saved_slide_cover(asset: CarouselCreatorAsset) -> SlideCover:
    """The slide-1 cover field that shows a generated image."""
    return SlideCover(
        asset_id=asset.id, kind=COVER_KIND_AI_IMAGE, staged_path=asset.relative_path
    )


def _aware(moment: datetime | None) -> datetime:
    """A comparable moment; SQLite gives naive ones."""
    if moment is None:
        return _NEVER
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


__all__ = [
    "CoverShelf",
    "CoverUses",
    "SavedCover",
    "least_used",
    "saved_slide_cover",
]
