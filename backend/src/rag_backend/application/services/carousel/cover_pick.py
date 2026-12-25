"""The publish-step slide-1 cover picker of a Ponto de Vista carousel.

The owner of a finished ``pov`` / ``pov_news`` carousel picks slide 1's image
among their library photos (role ``hook``) and the autopilot run's GrokBot
cover offer:

- a library photo is staged, bound as the slide-1 photo (``hook_asset_id``)
  and any GrokBot cover is cleared, so the default POV slide 1 shows it;
- the GrokBot offer is stored as ``slide_cover`` (the Telegram semantics);
- a cover Grok generated from the owner's photos for this carousel is stored
  as an ``ai_image`` ``slide_cover`` too, and so is a saved cover, one
  generated for another carousel of the same company.

A carousel of another company than the deployment's own is offered its company's
saved covers only: the photos and the GrokBot offer are the owner's.

Both write through ``SlideCoverSwitchService``: lock-version CAS under the
project lock, then the republish (slides + PDFs, hero images reused).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from rag_backend.application.services.carousel.cover_switch_guard import (
    ReviewStateSource,
    reopen_refusal,
)
from rag_backend.application.services.carousel.slide_cover_switch import (
    HookPhotoChoice,
    SlideCoverSwitchCommand,
    SlideCoverSwitchResult,
)
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_RUN_IN_PROGRESS,
)
from rag_backend.domain.constants.carousel_cover_pick import (
    COVER_SOURCE_LIBRARY,
    COVER_SOURCE_OFFER,
    ERR_COVER_PICK_ASSET_NOT_ALLOWED,
    ERR_COVER_PICK_NOT_COMPLETED,
    ERR_COVER_PICK_NOT_POV,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_IN_PROGRESS
from rag_backend.domain.constants.cover_generation import COVER_SOURCE_GENERATED
from rag_backend.domain.constants.cover_review_switch import (
    ERR_COVER_SWITCH_REQUIRES_REVIEW,
)
from rag_backend.domain.constants.saved_cover import COVER_SOURCE_SAVED
from rag_backend.domain.constants.slide_cover import COVER_KIND_AI_IMAGE
from rag_backend.domain.content_mode import is_pov_family
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.domain.models.saved_cover import saved_slide_cover
from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.business_profile import is_tenant_carousel


class CoverPickError(ValueError):
    """A refused pick; ``code`` is the public 422 detail."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class CoverLibrary(Protocol):
    """The owner's slide-1 photos and their staging."""

    async def photos(self, owner_id: str) -> tuple[CarouselCreatorAsset, ...]:
        """Library photos (role ``hook``) whose stored file exists."""
        ...

    async def stage(
        self, project: CarouselProject, asset: CarouselCreatorAsset
    ) -> None:
        """Copy the photo where the project's slides render."""
        ...


class CoverOfferSource(Protocol):
    """The GrokBot cover offered to the carousel's autopilot run, if any."""

    async def offer(self, project_id: str) -> SlideCover | None: ...


class GeneratedCoverSource(Protocol):
    """The covers Grok generated for a carousel (file present), newest first."""

    async def covers(self, project_id: str) -> tuple[CarouselCreatorAsset, ...]: ...


class SavedCoverSource(Protocol):
    """The covers a carousel may use again, least used first."""

    async def for_carousel(
        self, project: CarouselProject
    ) -> tuple[CarouselCreatorAsset, ...]: ...


class _NoSavedCovers:
    """No saved covers (a picker built without the library)."""

    @staticmethod
    async def for_carousel(
        project: CarouselProject,
    ) -> tuple[CarouselCreatorAsset, ...]:
        """Always empty."""
        del project
        return ()


class _NoGeneratedCovers:
    """No generated covers (a picker built without the generation store)."""

    @staticmethod
    async def covers(project_id: str) -> tuple[CarouselCreatorAsset, ...]:
        """Always empty."""
        del project_id
        return ()


class CoverSwitcher(Protocol):
    """Store the choice under the lock-version CAS and re-render."""

    async def switch(
        self, command: SlideCoverSwitchCommand
    ) -> SlideCoverSwitchResult: ...


@dataclass(frozen=True, kw_only=True)
class CoverPickDeps:
    """Where the options come from, how a pick is applied, and the approval."""

    library: CoverLibrary
    offers: CoverOfferSource
    switcher: CoverSwitcher
    review: ReviewStateSource
    generated: GeneratedCoverSource = field(default_factory=_NoGeneratedCovers)
    saved: SavedCoverSource = field(default_factory=_NoSavedCovers)


@dataclass(frozen=True, kw_only=True)
class CoverOption:
    """One image slide 1 may show."""

    asset_id: UUID
    source: str
    kind: str = ""


@dataclass(frozen=True, kw_only=True)
class CoverOptions:
    """What slide 1 shows now and what it may show instead."""

    current_asset_id: UUID | None
    options: tuple[CoverOption, ...]


@dataclass(frozen=True, kw_only=True)
class CoverPickCommand:
    """The project, the chosen asset and the lock version the caller read."""

    project: CarouselProject
    asset_id: UUID
    expected_version: int


@dataclass(frozen=True, kw_only=True)
class _Candidates:
    library: tuple[CarouselCreatorAsset, ...]
    offer: SlideCover | None
    generated: tuple[CarouselCreatorAsset, ...] = ()
    saved: tuple[CarouselCreatorAsset, ...] = ()

    @property
    def covers(self) -> tuple[CarouselCreatorAsset, ...]:
        """The generated images: this carousel's, then the saved ones."""
        return (*self.generated, *self.saved)


def current_cover_asset(project: CarouselProject) -> UUID | None:
    """The asset slide 1 shows: the GrokBot cover when chosen, else the photo."""
    if project.slide_cover is not None:
        return project.slide_cover.asset_id
    return project.hook_asset_id


def _assert_pov(project: CarouselProject) -> None:
    if not is_pov_family(project.content_mode):
        raise CoverPickError(ERR_COVER_PICK_NOT_POV)


def _assert_switchable(project: CarouselProject) -> None:
    """Completed, with no workflow run in flight (the republish invariant)."""
    _assert_pov(project)
    if project.status != CarouselStatus.COMPLETED:
        raise CoverPickError(ERR_COVER_PICK_NOT_COMPLETED)
    if project.phase_status == PHASE_STATUS_IN_PROGRESS:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_RUN_IN_PROGRESS)
        )


class CoverPickService:
    """List the slide-1 options of a POV carousel and apply the owner's pick."""

    def __init__(self, deps: CoverPickDeps) -> None:
        self._deps = deps

    async def options(self, project: CarouselProject) -> CoverOptions:
        """Photos, own generated covers, the GrokBot offer, then the saved covers.

        422 for a carousel without a slide-1 photo.
        """
        _assert_pov(project)
        found = await self._candidates(project)
        library = tuple(
            CoverOption(asset_id=asset.id, source=COVER_SOURCE_LIBRARY)
            for asset in found.library
        )
        generated = _image_options(found.generated, COVER_SOURCE_GENERATED)
        saved = _image_options(found.saved, COVER_SOURCE_SAVED)
        offer = found.offer
        offered = (
            (
                CoverOption(
                    asset_id=offer.asset_id, source=COVER_SOURCE_OFFER, kind=offer.kind
                ),
            )
            if offer is not None
            else ()
        )
        return CoverOptions(
            current_asset_id=current_cover_asset(project),
            options=(*library, *generated, *offered, *saved),
        )

    async def pick(self, command: CoverPickCommand) -> SlideCoverSwitchResult:
        """Stage, store and re-render; raises ``CoverPickError`` when refused.

        A published carousel is refused with ``cover_switch_requires_review``:
        its public slide 1 would change. An approved (or scheduled) one is
        switched and its review reopened by the switch, under the project lock,
        where the release is checked again.
        """
        project = command.project
        _assert_switchable(project)
        state = await self._deps.review.review_state(str(project.id))
        if state is not None and reopen_refusal(state) is not None:
            raise CoverPickError(ERR_COVER_SWITCH_REQUIRES_REVIEW)
        found = await self._candidates(project)
        offer = found.offer
        if offer is not None and offer.asset_id == command.asset_id:
            return await self._deps.switcher.switch(_switch_command(command, offer))
        made = next((a for a in found.covers if a.id == command.asset_id), None)
        if made is not None:
            return await self._deps.switcher.switch(
                _switch_command(command, saved_slide_cover(made))
            )
        photo = next((a for a in found.library if a.id == command.asset_id), None)
        if photo is None:
            raise CoverPickError(ERR_COVER_PICK_ASSET_NOT_ALLOWED)
        await self._deps.library.stage(project, photo)
        choice = HookPhotoChoice(asset_id=photo.id, staged_path=photo.relative_path)
        return await self._deps.switcher.switch(_switch_command(command, None, choice))

    async def _candidates(self, project: CarouselProject) -> _Candidates:
        """What slide 1 may show; each image once, under its first source."""
        project_id = str(project.id)
        generated = await self._deps.generated.covers(project_id)
        saved = await self._deps.saved.for_carousel(project)
        if is_tenant_carousel(project):
            return _Candidates(
                library=(),
                offer=None,
                generated=generated,
                saved=_others(saved, generated),
            )
        owner_id = project.owner_id or ""
        library = await self._deps.library.photos(owner_id) if owner_id else ()
        return _Candidates(
            library=library,
            offer=await self._deps.offers.offer(project_id),
            generated=generated,
            saved=_others(saved, generated),
        )


def _others(
    saved: tuple[CarouselCreatorAsset, ...], generated: tuple[CarouselCreatorAsset, ...]
) -> tuple[CarouselCreatorAsset, ...]:
    """The saved covers that were not made for this carousel."""
    own = {asset.id for asset in generated}
    return tuple(asset for asset in saved if asset.id not in own)


def _image_options(
    assets: tuple[CarouselCreatorAsset, ...], source: str
) -> tuple[CoverOption, ...]:
    return tuple(
        CoverOption(asset_id=asset.id, source=source, kind=COVER_KIND_AI_IMAGE)
        for asset in assets
    )


def _switch_command(
    command: CoverPickCommand,
    cover: SlideCover | None,
    hook_photo: HookPhotoChoice | None = None,
) -> SlideCoverSwitchCommand:
    return SlideCoverSwitchCommand(
        project_id=str(command.project.id),
        expected_version=command.expected_version,
        cover=cover,
        hook_photo=hook_photo,
    )


__all__ = [
    "CoverLibrary",
    "CoverOfferSource",
    "CoverOption",
    "CoverOptions",
    "CoverPickCommand",
    "CoverPickDeps",
    "CoverPickError",
    "CoverPickService",
    "CoverSwitcher",
    "GeneratedCoverSource",
    "SavedCoverSource",
    "current_cover_asset",
]
