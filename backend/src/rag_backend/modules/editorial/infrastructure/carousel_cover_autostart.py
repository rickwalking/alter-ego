"""One automatic slide-1 cover generation for a fresh autopilot carousel.

The caller (the autopilot) decides consent; this helper runs the existing
request path: up to three of the owner's library photos (role ``hook``), the
least recently used first, as references, the same caps and the same tracked
background task. That task first writes a scene about the carousel topic (see
``carousel_cover_scene``); without one the topic is the direction. Every
refusal of the manual path applies here (not a POV carousel, a cap reached, a
generation already pending) and becomes a skip with the refusal's code as the
reason; a monthly limit also names the limit and the owner, so the autopilot
can tell them. A carousel that already has a generation row (any status) is
skipped, so a re-driven or retried run never enqueues a second job. So is a
carousel of another company: the photo library is the owner's.

Once the run settles ``succeeded`` the cover becomes slide 1's cover, unless
a cover was already chosen or the owner chose one since the job was
scheduled (see ``carousel_cover_autoselect``). The generation row records
that the autopilot started it and slide 1's cover fields at scheduling, so
the drive also asks for it at each gate, after any restart (see
``carousel_cover_gate_select``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_autoselect import cover_baseline
from rag_backend.application.services.carousel.cover_photo_rotation import (
    rotate_photos,
)
from rag_backend.domain.constants.cover_generation import (
    COVER_GENERATION_MONTHLY_ATTEMPTS,
    COVER_GENERATION_MONTHLY_CAP,
    COVER_GENERATION_PROMPT_MIN_LEN,
    ERR_COVER_GENERATION_MONTHLY_ATTEMPTS,
    ERR_COVER_GENERATION_MONTHLY_CAP,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import is_tenant_carousel
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    CarouselAutomationAcl,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_gate_select import (
    select_cover_at_gate,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
    cover_generation_service,
    cover_run_wiring,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_pick import (
    EditorialCoverLibrary,
)

if TYPE_CHECKING:
    from rag_backend.application.services.carousel.cover_generation import (
        CoverGenerationRun,
    )

REASON_AUTO_COVER_ALREADY_EXISTS = "already_exists"
REASON_AUTO_COVER_NO_PROJECT = "no_project"
REASON_AUTO_COVER_NO_PHOTOS = "no_photos"
REASON_AUTO_COVER_OTHER_COMPANY = "other_company"
REASON_AUTO_COVER_NO_DIRECTION = "no_direction"
REASON_AUTO_COVER_UNAVAILABLE = "bridge_unavailable"
REASON_AUTO_COVER_REFUSED = "refused"


@dataclass(frozen=True, kw_only=True)
class MonthlyCoverLimit:
    """The monthly limit that refused the owner's cover.

    ``counts_attempts`` is True for the attempt ceiling (failures included).
    """

    owner_id: str
    limit: int
    counts_attempts: bool


@dataclass(frozen=True)
class AutoCoverOutcome:
    """Whether the job was recorded and scheduled, and why not.

    ``monthly_limit`` is set only when a monthly limit refused the job.
    """

    scheduled: bool
    reason: str = ""
    generation_id: str = ""
    monthly_limit: MonthlyCoverLimit | None = None


def _skip(reason: str) -> AutoCoverOutcome:
    return AutoCoverOutcome(scheduled=False, reason=reason)


def _refused(owner_id: str, code: str) -> AutoCoverOutcome:
    """The skip of a refused request, with the monthly limit when that was it."""
    limits = {
        ERR_COVER_GENERATION_MONTHLY_CAP: COVER_GENERATION_MONTHLY_CAP,
        ERR_COVER_GENERATION_MONTHLY_ATTEMPTS: COVER_GENERATION_MONTHLY_ATTEMPTS,
    }
    reason = f"{REASON_AUTO_COVER_REFUSED}:{code}"
    if code not in limits:
        return _skip(reason)
    return AutoCoverOutcome(
        scheduled=False,
        reason=reason,
        monthly_limit=MonthlyCoverLimit(
            owner_id=owner_id,
            limit=limits[code],
            counts_attempts=code == ERR_COVER_GENERATION_MONTHLY_ATTEMPTS,
        ),
    )


async def selected_photos(session: AsyncSession, owner_id: str) -> tuple[UUID, ...]:
    """Up to three of the owner's library photos, the least recently used first.

    The owner's lock is held until the generation is recorded, so two carousels
    starting together take different photos.
    """
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        SqlCoverGenerationRepository,
    )
    from rag_backend.modules.editorial.infrastructure.cover_history import CoverHistory

    library = await EditorialCoverLibrary(session).photos(owner_id)
    await SqlCoverGenerationRepository(session).lock_owner(owner_id)
    last_used = await CoverHistory(session).photo_uses(owner_id)
    return rotate_photos([asset.id for asset in library], last_used)


def _unfit(project: CarouselProject) -> str | None:
    """Why the carousel itself can get no automatic cover, or None."""
    if is_tenant_carousel(project):
        return REASON_AUTO_COVER_OTHER_COMPANY
    if len(project.topic.strip()) < COVER_GENERATION_PROMPT_MIN_LEN:
        return REASON_AUTO_COVER_NO_DIRECTION
    return None


async def schedule_autopilot_cover(
    session: AsyncSession, project_id: str
) -> AutoCoverOutcome:
    """Record one pending cover generation and schedule its background run."""
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        SqlCoverGenerationRepository,
    )

    project = await CarouselAutomationAcl(session).load_project(project_id)
    if project is None or not project.owner_id:
        return _skip(REASON_AUTO_COVER_NO_PROJECT)
    if await SqlCoverGenerationRepository(session).for_project(project_id):
        return _skip(REASON_AUTO_COVER_ALREADY_EXISTS)
    unfit = _unfit(project)
    if unfit is not None:
        return _skip(unfit)
    selected = await selected_photos(session, project.owner_id)
    if not selected:
        return _skip(REASON_AUTO_COVER_NO_PHOTOS)
    return await _start_cover(session, project, selected)


async def _start_cover(
    session: AsyncSession, project: CarouselProject, photos: tuple[UUID, ...]
) -> AutoCoverOutcome:
    """Start and schedule through the existing request path."""
    wiring = _wiring(len(photos))
    if wiring is None:
        return _skip(REASON_AUTO_COVER_UNAVAILABLE)
    run = await _record_generation(session, project, photos)
    if isinstance(run, AutoCoverOutcome):
        return run
    _schedule(wiring, run, project)
    return AutoCoverOutcome(scheduled=True, generation_id=str(run.generation.id))


async def _record_generation(
    session: AsyncSession, project: CarouselProject, photos: tuple[UUID, ...]
) -> CoverGenerationRun | AutoCoverOutcome:
    """The pending generation, or the refusal as a skip."""
    from rag_backend.application.services.carousel.cover_generation import (
        CoverGenerationError,
        StartCoverGeneration,
    )
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        AutopilotCoverGenerationRepository,
    )

    store = AutopilotCoverGenerationRepository(session, cover_baseline(project))
    try:
        return await cover_generation_service(session, store).start(
            StartCoverGeneration(
                project=project,
                user_id=project.owner_id or "",
                photo_ids=photos,
                prompt=project.topic.strip(),
                confirmed=True,
            )
        )
    except CoverGenerationError as exc:
        return _refused(project.owner_id or "", exc.code)


def _schedule(
    wiring: CoverRunWiring, run: CoverGenerationRun, project: CarouselProject
) -> None:
    """Hand the scene, the run and the slide-1 selection to the background task."""
    from rag_backend.application.services.carousel.cover_generation_tasks import (
        schedule_cover_generation,
    )
    from rag_backend.modules.editorial.infrastructure.carousel_cover_scene import (
        scened_cover_task,
    )

    task = scened_cover_task(wiring, run, project)
    schedule_cover_generation(task, str(run.generation.id))


def _wiring(photo_count: int) -> CoverRunWiring | None:
    """The bridge wiring; None when the image bridge is not configured."""
    from rag_backend.agents.cover_generation_prompts import cover_prompt_for
    from rag_backend.modules.image_bridge import ImageBridgeConfigError

    try:
        return cover_run_wiring(cover_prompt_for(photo_count))
    except ImageBridgeConfigError:
        return None


__all__ = [
    "REASON_AUTO_COVER_ALREADY_EXISTS",
    "REASON_AUTO_COVER_NO_DIRECTION",
    "REASON_AUTO_COVER_NO_PHOTOS",
    "REASON_AUTO_COVER_NO_PROJECT",
    "REASON_AUTO_COVER_OTHER_COMPANY",
    "REASON_AUTO_COVER_REFUSED",
    "REASON_AUTO_COVER_UNAVAILABLE",
    "AutoCoverOutcome",
    "MonthlyCoverLimit",
    "schedule_autopilot_cover",
    "select_cover_at_gate",
    "selected_photos",
]
